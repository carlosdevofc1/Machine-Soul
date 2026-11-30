from pathlib import Path
import pygame

BASE_DIR = Path(__file__).resolve().parent


class Animator:
    def __init__(self, folder_path, scale=1.0, default_fps=10):
        self.animations = {}
        self.default_fps = default_fps
        self.current_anim = None
        self.frame_index = 0.0
        self.loop = True
        self.finished = False

        base_path = Path(folder_path)
        if not base_path.is_absolute() and not base_path.exists():
            base_path = BASE_DIR / folder_path

        if base_path.exists():
            for state_dir in base_path.iterdir():
                if state_dir.is_dir():
                    frames = []
                    png_files = sorted(
                        state_dir.glob("*.png"),
                        key=lambda p: int(p.stem) if p.stem.isdigit() else p.stem,
                    )
                    for img_path in png_files:
                        img = pygame.image.load(str(img_path)).convert_alpha()
                        if scale != 1.0:
                            w = int(img.get_width() * scale)
                            h = int(img.get_height() * scale)
                            img = pygame.transform.scale(img, (w, h))
                        frames.append(img)

                    if frames:
                        self.animations[state_dir.name] = frames

        if self.animations:
            self.current_anim = next(iter(self.animations))

    def play(self, anim_name, loop=True, fps=None):
        if anim_name not in self.animations:
            return
        if self.current_anim != anim_name:
            self.current_anim = anim_name
            self.frame_index = 0.0
            self.loop = loop
            self.finished = False
        if fps is not None:
            self.default_fps = fps

    def update(self, dt):
        if not self.current_anim or self.finished:
            return

        frames = self.animations[self.current_anim]
        self.frame_index += self.default_fps * dt

        if self.frame_index >= len(frames):
            if self.loop:
                self.frame_index %= len(frames)
            else:
                self.frame_index = len(frames) - 1
                self.finished = True

    def get_current_frame(self):
        if not self.current_anim:
            return None
        frames = self.animations[self.current_anim]
        return frames[int(self.frame_index)]

    def draw(
        self,
        surface,
        hitbox_rect,
        facing=1,
        flash=False,
        offset_y=0,
        align="midbottom",
    ):
        image = self.get_current_frame()
        if image is None:
            return False

        if facing == -1:
            image = pygame.transform.flip(image, True, False)

        if align == "center":
            draw_rect = image.get_rect(
                center=(hitbox_rect.centerx, hitbox_rect.centery + offset_y)
            )
        else:
            draw_rect = image.get_rect(
                midbottom=(hitbox_rect.centerx, hitbox_rect.bottom + offset_y)
            )

        surface.blit(image, draw_rect)

        if flash:
            flash_img = image.copy()
            flash_img.fill((185, 185, 185), special_flags=pygame.BLEND_RGB_ADD)
            surface.blit(flash_img, draw_rect)

        return True