"""Offscreen OpenGL 3.3 assembly viewport, also usable with Mesa llvmpipe."""

import math
import sys

import moderngl as gl
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QWidget

from .assembly import assembly, mesh, roof, stem_extension, turn

VERTEX = """
#version 330
in vec3 point;
in vec3 normal;
in mat4 model;
in vec3 paint;
uniform mat4 view;
uniform vec3 scale;
out vec3 surface;
out vec3 color;
void main() {
    mat4 pose = view * model;
    gl_Position = vec4((pose * vec4(point,1)).xyz * scale, 1);
    surface = normalize(transpose(inverse(mat3(pose))) * normal);
    color = paint;
}
"""

FRAGMENT = """
#version 330
in vec3 surface;
in vec3 color;
out vec4 result;

float lobe(float x) { return exp2(-x*x); }

void main() {
    vec3 n = normalize(surface);
    vec3 eye = vec3(0.,0.,1.);
    vec3 r = reflect(-eye,n);
    vec3 key = normalize(vec3(-0.55,0.8,0.5));
    float ndv = clamp(n.z,0.,1.);
    float edge = (1.-ndv)*(1.-ndv);
    float lit = max(0.,dot(key,n));
    float fill = max(0.,dot(normalize(vec3(.92,.4,.14)),n));
    float polish = smoothstep(.06,.75,color.g);
    // Soft rectangular sources and dark flags reflected in the metal.
    float left = lobe(3.8*(r.x+.73)) * smoothstep(-.65,.3,r.z);
    float right = lobe(7.*(r.x-.83)) * smoothstep(-.82,.13,r.z);
    float ceiling = lobe(4.*(r.y-.74));
    float rim = lobe(5.*(r.z+.84));
    float shine = pow(max(dot(n,normalize(eye+key)),0.),58.);
    vec3 reflection = vec3(1.,.97,.88)*(.49*left+.7*shine)
                    + vec3(.77,.89,1.)*(.53*right+.37*ceiling+.32*rim);
    float diffuse = .415 + .51*lit + .355*fill + .12*n.y;
    vec3 metal = color*diffuse + reflection*(.16+.84*polish+.24*edge);
    // Shoulder on bright reflections retains the colour of polished surfaces.
    vec3 highlights = max(metal-.77,0.);
    result = vec4(min(metal,vec3(.77)) + .23*highlights/(.23+highlights),1);
}
"""

POST = """
#version 330
uniform sampler2D scene;
uniform sampler2D depth;
uniform vec2 res;
uniform float radius;
uniform float zscale;
uniform mat3 ground;
uniform float spacing;
uniform float extent;
uniform float visibility;
out vec4 frag;

float grid(vec2 coord,vec2 width){
    vec2 d=abs(fract(coord+.5)-.5)/width;
    return 1.-smoothstep(.0,.9,min(d.x,d.y));
}

void main(){
    vec2 uv=gl_FragCoord.xy/res;
    float z=texture(depth,uv).r;
    vec2 slope=vec2(dFdx(z),dFdy(z))*zscale;
    if(z>=1.){
        vec2 p=(ground*vec3(uv*2.-1.,1.)).xy;
        vec2 cell=p/spacing;
        vec2 width=(abs(ground[0].xy)/res.x+abs(ground[1].xy)/res.y)*2./spacing;
        float lines = .15*grid(cell,width)+.85*grid(cell*.2,width*.2);
        float dist = length(vec2(max(0.,abs(p.x)-extent),p.y));
        float spot = exp(-dot(uv-.5,uv-.5)*5.);
        float alpha = visibility*exp(-dist*.22);
        vec2 contact = vec2((p.x+extent)*2.,p.y);
        float shadow = .55*exp(-dist*dist*.84) + .36*exp(-dot(contact,contact)*2.);
        vec3 bg=vec3(.067,.078,.09) + spot*vec3(.069,.078,.085);
        bg += vec3(.104,.128,.15)*alpha*lines;
        frag=vec4(bg*(1.-shadow*visibility),1);
        return;
    }
    vec3 c=texture(scene,uv).rgb;
    float occ=0.;
    vec2 offset=vec2(1,0);
    for(int i=0;i<14;i++){
        offset=mat2(-.737,.676,-.676,-.737)*offset;
        float t=.08+float(i)*.068;
        float d=(z-texture(depth,uv+offset*t*radius/res).r)*zscale;
        d+=clamp(dot(offset,slope)*t*radius,-.18,.18);
        occ+=smoothstep(.006,.085*t+.01,d)*(1.-smoothstep(.15,.9,d));
    }
    // Look for nearby occluders along the key light ray.
    float shadow=0.;
    vec2 ray = vec2(-.75,1.);
    for(int i=1;i<=10;i++){
        float t=float(i)*.18;
        float dz=(z-texture(depth,uv+ray*t*radius/res).r)*zscale - t*.11;
        float bias=.009+t*.015;
        float hit=smoothstep(bias,2.*bias,dz)*(1.-smoothstep(.24,.7,dz));
        shadow=max(shadow, hit*(1.-t*.5));
    }
    frag=vec4(c*(1.-.061*occ)*(1.-.31*shadow),1.);
}
"""


def throw_radius(engine):
    """Envelope of the rotating big ends, crank webs and flywheel."""
    return max(0.87 * engine.bore, engine.stroke / 2 + 0.31 * engine.bore)


def camera(engine, yaw, pitch, zoom, aspect, pan, sleeves=True):
    """Fit each cylinder's swept envelope in orthographic projection."""
    c, s = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    rot = np.array([[c, 0, -s], [-s * sp, cp, -c * sp], [s * cp, sp, c * cp]])
    b = engine.bore
    n = len(engine.phases)
    end = n * 1.19 * b * 0.5
    bounds = []

    def cylinder(base, axis, low, high, radius):
        # Projection of a transverse disc along each camera axis.
        extent = radius * np.sqrt(np.maximum(0, 1 - (rot @ axis) ** 2))
        for value in low, high:
            center = rot @ (base + axis * value)
            bounds.extend((center - extent, center + extent))

    shaft = np.array([1.0, 0, 0])
    origin = np.zeros(3)
    cylinder(origin, shaft, -end - 0.33 * b, -end, 0.87 * b)
    cylinder(origin, shaft, end, end + 0.4 * b, 0.375 * b)
    cylinder(origin, shaft, -end, end, engine.stroke / 2 + 0.31 * b)
    for i in range(n):
        base = (i - (n - 1) * 0.5) * 1.19 * b * shaft
        bank = math.radians(engine.bank_angle * 0.5 * (-1 if i % 2 else 1))
        axis = turn(bank)[:3, 1]
        if sleeves:
            cylinder(
                base,
                axis,
                engine.rod - engine.stroke / 2 - 0.28 * b,
                roof(engine) + 0.032 * b,
                0.576 * b,
            )
            cylinder(
                base,
                axis,
                roof(engine),
                roof(engine) + 0.46 * b + stem_extension(engine),
                0.5 * b,
            )
        else:
            cylinder(
                base,
                axis,
                engine.rod - engine.stroke / 2 - 0.24 * b,
                engine.rod + engine.stroke / 2 + 0.25 * b,
                0.5 * b,
            )
    lo, hi = np.min(bounds, axis=0), np.max(bounds, axis=0)
    width, height, depth = hi - lo
    view = np.eye(4)
    view[:3, :3] = rot
    view[:3, 3] = -(hi + lo) * 0.5
    half = max(width / aspect, height) * 0.539 / zoom
    view[:2, 3] += np.array(pan) * half * 2 * [aspect, 1]
    return view, (1 / (half * aspect), 1 / half, -1.86 / depth)


def floor_transform(engine, view, scale):
    """Project orthographic camera rays onto a plane below the crankshaft."""
    direction = view[2, :3]
    inverse = view[:3, :3].T @ np.column_stack(
        (np.diag(1 / np.array(scale))[:, :2], -view[:3, 3])
    )
    heights = inverse[1].copy()
    heights[2] += throw_radius(engine)
    inverse -= np.outer(direction, heights) / max(0.015, direction[1])
    return inverse[[0, 2, 1]] / engine.bore


class Renderer:
    def __init__(self):
        options = {"backend": "egl"} if sys.platform.startswith("linux") else {}
        try:
            self.ctx = ctx = gl.create_standalone_context(require=330, **options)
        except Exception as exc:
            # glcontext platform backends can raise plain Exception.
            raise RuntimeError(f"Unable to initialize OpenGL 3.3: {exc}") from exc
        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.post = ctx.program(
            vertex_shader="""
#version 330
void main(){
    gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0,1);
}""",
            fragment_shader=POST,
        )
        self.screen = ctx.vertex_array(self.post, [])
        self.parts = {}
        self.targets = []
        self.size = None

    def part(self, kind, compact):
        # Keep full circular profiles and helical detail when inspecting close up.
        key = (kind, compact and kind in {"round", "small", "spring", "hex"})
        if key not in self.parts:
            ctx = self.ctx
            points, indices = np.unique(mesh(*key), axis=0, return_inverse=True)
            vertices = ctx.buffer(points.tobytes())
            ibo = ctx.buffer(indices.astype("u2").tobytes())
            poses = ctx.buffer(reserve=256 * 19 * 4, dynamic=True)
            vao = ctx.vertex_array(
                self.program,
                [
                    (vertices, "3f 3f", "point", "normal"),
                    (poses, "16f 3f /i", "model", "paint"),
                ],
                index_buffer=ibo,
                index_element_size=2,
            )
            self.parts[key] = (vao, poses, vertices, ibo)
        return self.parts[key]

    def resize(self, size):
        if size == self.size:
            return
        for obj in self.targets:
            obj.release()
        ctx = self.ctx
        self.color = ctx.texture(size, 4)
        self.depth = ctx.depth_texture(size)
        self.depth.compare_func = ""
        self.depth.filter = (gl.NEAREST, gl.NEAREST)
        self.depth.repeat_x = self.depth.repeat_y = False
        self.scene = ctx.framebuffer(self.color, self.depth)
        self.image = ctx.simple_framebuffer(size)
        self.targets = [
            self.scene,
            self.image,
            self.color,
            self.depth,
            *self.image.color_attachments,
            self.image.depth_attachment,
        ]
        self.size = size

    def render(self, run, angle, w, h, yaw, pitch, zoom, pan, sleeves):
        self.resize((w, h))
        view, scale = camera(run.engine, yaw, pitch, zoom, w / h, pan, sleeves)
        self.program["view"].write(view.T.astype("f4").tobytes())
        self.program["scale"].value = tuple(scale)
        self.scene.use()
        self.ctx.enable_only(gl.DEPTH_TEST | gl.CULL_FACE)
        self.scene.clear()
        compact = h * scale[1] * run.engine.bore / 2 < 80
        for key, instances in assembly(run, angle, sleeves).items():
            vao, buf, *_ = self.part(key, compact)
            data = np.array(instances, "f4")
            if data.nbytes > buf.size:
                buf.orphan(data.nbytes)
            buf.write(data)
            vao.render(instances=len(instances))
        self.image.use()
        self.ctx.enable_only(0)
        self.color.use(0)
        self.depth.use(1)
        self.post["scene"].value = 0
        self.post["depth"].value = 1
        self.post["res"].value = (w, h)
        b = run.engine.bore
        self.post["radius"].value = max(3, h * scale[1] * b * 0.084)
        self.post["zscale"].value = -2 / (scale[2] * b)
        self.post["ground"].write(
            floor_transform(run.engine, view, scale).T.astype("f4").tobytes()
        )
        self.post["extent"].value = len(run.engine.phases) * 0.595 + 0.16
        self.post["spacing"].value = 10 ** round(math.log10(b * 0.124 / zoom)) / b
        self.post["visibility"].value = min(1, max(0, (view[2, 1] - 0.015) * 6))
        self.screen.render(vertices=3)
        data = self.image.read(components=4)
        frame = QImage(data, w, h, w * 4, QImage.Format.Format_RGBA8888)
        if hasattr(frame, "flipped"):
            return frame.flipped(Qt.Orientation.Vertical)
        return frame.mirrored(False, True)

    def release(self):
        for obj in self.targets:
            obj.release()
        for objects in self.parts.values():
            for obj in objects:
                obj.release()
        self.screen.release()
        self.program.release()
        self.post.release()
        self.ctx.release()


class Viewport(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(190)
        self.setAccessibleName(
            "3D engine. Arrows orbit, plus and minus zoom, Home resets."
        )
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.run = None
        self._last_request = None
        self._frame = None
        self.angle = 0
        self.sleeves = True
        self.moving = False
        self.dragging = False
        try:
            self.renderer = Renderer()
        except gl.Error as exc:
            raise RuntimeError(f"Unable to initialize renderer: {exc}") from exc
        self.reset()

    def reset(self):
        self.yaw = -0.42
        self.pitch = 0.26
        self.zoom = 1.0
        self.pan = (0.0, 0.0)
        self.update()

    def paintEvent(self, event):
        if self.run is None:
            return
        w, h = self.width(), self.height()
        ratio = 1 if self.moving or self.dragging or w * h > 1_000_000 else 2
        request = (
            self.run,
            self.angle,
            w * ratio,
            h * ratio,
            self.yaw,
            self.pitch,
            self.zoom,
            self.pan,
            self.sleeves,
        )
        # Redraws of overlapping controls should not force a second render.
        if request != self._last_request:
            self._frame = self.renderer.render(*request)
            self._last_request = request
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.rect(), self._frame)
        painter.end()

    def mousePressEvent(self, event):
        self.dragging = True
        self.last = event.position()
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if not event.buttons():
            return
        delta = event.position() - self.last
        self.last = event.position()
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.orbit(-delta.x() * 0.008, delta.y() * 0.008)
        else:
            self.pan = (
                self.pan[0] + delta.x() / self.width(),
                self.pan[1] - delta.y() / self.height(),
            )
        self.update()

    def mouseReleaseEvent(self, event):
        self.dragging = False
        self.update()
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self, event):
        self.reset()

    def orbit(self, dx, dy):
        self.yaw += dx
        self.pitch = max(-1.55, min(1.55, self.pitch + dy))
        self.update()

    def magnify(self, ratio):
        self.zoom = max(0.25, min(8.0, self.zoom * ratio))
        self.update()

    def wheelEvent(self, event):
        self.magnify(1.13 ** (event.angleDelta().y() / 120))

    def keyPressEvent(self, event):
        key = Qt.Key
        commands = {
            key.Key_Left: lambda: self.orbit(-0.1, 0),
            key.Key_Right: lambda: self.orbit(0.1, 0),
            key.Key_Up: lambda: self.orbit(0, 0.1),
            key.Key_Down: lambda: self.orbit(0, -0.1),
            key.Key_Plus: lambda: self.magnify(1.1),
            key.Key_Minus: lambda: self.magnify(1 / 1.1),
            key.Key_Home: self.reset,
        }
        if event.key() in commands:
            commands[event.key()]()
        else:
            super().keyPressEvent(event)
