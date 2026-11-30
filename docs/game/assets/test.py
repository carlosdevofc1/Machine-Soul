import base64
import io
import json
from pathlib import Path
import pygame


def extract_piskel(piskel_path, output_dir):
    pygame.init()
    data = json.loads(Path(piskel_path).read_text(encoding="utf-8"))
    piskel = data["piskel"]
    w, h = piskel["width"], piskel["height"]

    layers = [json.loads(layer_str) for layer_str in piskel["layers"]]
    frame_count = max(layer["frameCount"] for layer in layers)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    frames = [pygame.Surface((w, h), pygame.SRCALPHA) for _ in range(frame_count)]

    for layer in layers:
        for chunk in layer["chunks"]:
            b64_data = chunk["base64PNG"].split(",", 1)[1]
            sheet = pygame.image.load(io.BytesIO(base64.b64decode(b64_data)))
            for col, frame_ids in enumerate(chunk["layout"]):
                for frame_idx in frame_ids:
                    if 0 <= frame_idx < frame_count:
                        sub = sheet.subsurface((col * w, 0, w, h))
                        frames[frame_idx].blit(sub, (0, 0))

    for i, frame in enumerate(frames):
        pygame.image.save(frame, str(out / f"{i}.png"))
    print(f"Extraídos {frame_count} quadros para {out}/")


if __name__ == "__main__":
    extract_piskel("player-move.piskel", "assets/player/run")
    extract_piskel("player-jump.piskel", "assets/player/jump")
    extract_piskel("player-atack.piskel", "assets/player/attack")