import pymunk


class PhysicsEngine:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.space = pymunk.Space()
        self.space.gravity = (0, 980.0)
        self.space.damping = 0.985
        self.perches = []
        self.perch_shapes = []
        self.window_shapes = []
        self.create_boundaries()
        self.create_high_perches()

    def create_boundaries(self):
        static_body = self.space.static_body
        floor_y = self.height - 48
        walls = [
            pymunk.Segment(static_body, (0, floor_y), (self.width, floor_y), 1.0),
            pymunk.Segment(static_body, (2, -500), (2, self.height), 2.0),
            pymunk.Segment(static_body, (self.width - 2, -500), (self.width - 2, self.height), 2.0),
            pymunk.Segment(static_body, (0, -320), (self.width, -320), 2.0)
        ]
        flt = pymunk.ShapeFilter(categories=0b0001)
        for w in walls:
            w.friction = 1.65
            w.elasticity = 0.05
            w.filter = flt
            self.space.add(w)

    def create_high_perches(self):
        static_body = self.space.static_body
        w = self.width
        h = self.height
        raw_perches = [
            (int(w * 0.06), int(w * 0.28), int(h * 0.68)),
            (int(w * 0.72), int(w * 0.94), int(h * 0.65)),
            (int(w * 0.34), int(w * 0.66), int(h * 0.50)),
            (int(w * 0.12), int(w * 0.36), int(h * 0.34)),
            (int(w * 0.64), int(w * 0.88), int(h * 0.32))
        ]
        flt = pymunk.ShapeFilter(categories=0b0010)
        for (x1, x2, py) in raw_perches:
            self.perches.append((x1, x2, py))
            seg = pymunk.Segment(static_body, (x1, py), (x2, py), 1.0)
            seg.friction = 1.85
            seg.elasticity = 0.02
            seg.filter = flt
            self.space.add(seg)
            self.perch_shapes.append(seg)

    def update_window_colliders(self, rects):
        if self.window_shapes:
            for s in list(self.window_shapes):
                try:
                    self.space.remove(s)
                except Exception:
                    pass
            self.window_shapes.clear()

    def step(self, dt):
        try:
            safe_dt = min(0.033, max(0.004, float(dt)))
            if safe_dt > 0.022:
                sub_steps = 4
            elif safe_dt < 0.014:
                sub_steps = 2
            else:
                sub_steps = 3
            sub_dt = safe_dt / sub_steps
            for _ in range(sub_steps):
                self.space.step(sub_dt)
        except Exception:
            pass
