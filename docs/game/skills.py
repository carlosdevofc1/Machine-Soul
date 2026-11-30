import random
import pygame


class PlayerSpellProjectile:
    """Magia disparada pelo jogador: causa 40% do dano normal."""

    def __init__(self, x, y, direction, damage, speed=760):
        self.pos = pygame.math.Vector2(x, y)
        self.rect = pygame.Rect(x - 16, y - 10, 32, 20)
        self.vel_x = direction * speed
        self.damage = max(1, round(damage))
        self.alive = True
        self.lifetime = 1.4

    def update(self, dt, platforms):
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return

        self.pos.x += self.vel_x * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        for plat in platforms:
            if self.rect.colliderect(plat):
                self.alive = False
                break

    def draw(self, surface):
        pygame.draw.ellipse(surface, (85, 195, 255), self.rect)
        inner = self.rect.inflate(-10, -8)
        pygame.draw.ellipse(surface, (235, 250, 255), inner)


ACTIVE_SKILLS = [
    {
        "id": "shadow_slash",
        "name": "Extensão Sombria",
        "tag": "ATIVA (AUTOMÁTICA)",
        "desc": "Na distância máxima do corte, uma sombra repete o golpe com 50% do dano.",
    },
    {
        "id": "magic_shot",
        "name": "Disparo Arcano [F]",
        "tag": "ATIVA (TECLA F / K)",
        "desc": "Lança magia à distância com 40% do dano normal e recarga mais lenta.",
    },
]

PASSIVE_SKILLS = [
    {
        "id": "damage_dash",
        "name": "Dash Cortante",
        "tag": "PASSIVA",
        "desc": "Atravessar inimigos durante o dash causa o dano completo da espada.",
    },
    {
        "id": "damage_up",
        "name": "Lâmina Brutal",
        "tag": "PASSIVA",
        "desc": "Aumenta o dano base dos ataques em +50%.",
    },
    {
        "id": "max_hp_up",
        "name": "Carapaça Vital",
        "tag": "PASSIVA",
        "desc": "Aumenta a vida máxima em +3 máscaras.",
    },
    {
        "id": "attack_speed_up",
        "name": "Fúria Veloz",
        "tag": "PASSIVA",
        "desc": "Aumenta a velocidade de ataque em +50%.",
    },
    {
        "id": "emergency_heal",
        "name": "Foco Sacrificial",
        "tag": "PASSIVA (USO ÚNICO)",
        "desc": "Cura 3 de vida agora, mas ocupa 1 dos seus 2 espaços de passiva.",
    },
]


class SkillDraft:
    """Gerencia a escolha de 1 habilidade ativa e até 2 habilidades passivas."""

    def __init__(self):
        self.open = False
        self.step = "ACTIVE"  # "ACTIVE" ou "PASSIVE"
        self.options = []
        self.remaining_passives = []

    def start(self, player):
        player.reset_skills()
        self.open = True
        self.step = "ACTIVE"
        self.options = list(ACTIVE_SKILLS)
        self.remaining_passives = list(PASSIVE_SKILLS)

    def handle_key(self, key, player):
        if not self.open:
            return

        if key == pygame.K_ESCAPE:
            self.open = False
            return

        index_map = {
            pygame.K_1: 0,
            pygame.K_2: 1,
            pygame.K_3: 2,
        }
        if key not in index_map:
            return

        idx = index_map[key]
        if idx >= len(self.options):
            return

        chosen = self.options[idx]

        if self.step == "ACTIVE":
            player.equip_active(chosen)
            self.step = "PASSIVE"
            self._roll_passive_options()
        elif self.step == "PASSIVE":
            player.equip_passive(chosen)
            self.remaining_passives = [
                p for p in self.remaining_passives if p["id"] != chosen["id"]
            ]
            if len(player.passives) >= 2 or not self.remaining_passives:
                self.open = False
            else:
                self._roll_passive_options()

    def _roll_passive_options(self):
        count = min(3, len(self.remaining_passives))
        self.options = random.sample(self.remaining_passives, count)

    def _wrap_text(self, text, font, max_width):
        words = text.split(" ")
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            if font.size(test)[0] <= max_width:
                current = test
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    def draw(self, surface, title_font, body_font, small_font, player):
        if not self.open:
            return

        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((12, 12, 18, 215))
        surface.blit(overlay, (0, 0))

        if self.step == "ACTIVE":
            header_text = "ESCOLHA 1 HABILIDADE ATIVA"
        else:
            slot_num = len(player.passives) + 1
            header_text = f"ESCOLHA A PASSIVA ({slot_num}/2)"

        header = title_font.render(header_text, True, (245, 235, 190))
        surface.blit(header, header.get_rect(center=(640, 145)))

        sub = small_font.render(
            "Pressione [1], [2] ou [3] para escolher   |   [ESC] Fechar",
            True,
            (165, 170, 190),
        )
        surface.blit(sub, sub.get_rect(center=(640, 188)))

        card_w = 310
        card_h = 250
        gap = 36
        total_w = len(self.options) * card_w + (len(self.options) - 1) * gap
        start_x = (1280 - total_w) // 2
        card_y = 240

        for i, skill in enumerate(self.options):
            cx = start_x + i * (card_w + gap)
            rect = pygame.Rect(cx, card_y, card_w, card_h)

            border_color = (110, 200, 255) if self.step == "ACTIVE" else (235, 175, 85)
            pygame.draw.rect(surface, (30, 32, 44), rect, border_radius=10)
            pygame.draw.rect(surface, border_color, rect, width=2, border_radius=10)

            key_badge = title_font.render(f"[{i + 1}]", True, border_color)
            surface.blit(key_badge, (cx + 18, card_y + 16))

            tag_surf = small_font.render(skill["tag"], True, (150, 160, 185))
            surface.blit(tag_surf, (cx + 68, card_y + 22))

            name_surf = body_font.render(skill["name"], True, (245, 245, 250))
            surface.blit(name_surf, (cx + 18, card_y + 66))

            lines = self._wrap_text(skill["desc"], small_font, card_w - 36)
            for line_idx, line in enumerate(lines):
                line_surf = small_font.render(line, True, (205, 210, 225))
                surface.blit(line_surf, (cx + 18, card_y + 114 + line_idx * 26))