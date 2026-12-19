"""게임에 나오는 것들 — Background(배경), Player(플레이어), Bullet(총알), Enemy(적)."""
import os
import random

import pygame

from settings import (
    ASSET_DIR, WIDTH, HEIGHT,
    PLAYER_FRAME, BULLET_FRAME, ENEMY_FRAMES,
    BACKGROUND_IMAGE, CLOUDS_IMAGE, BACKGROUND_SCALE, BACKGROUND_SPEED, CLOUDS_SPEED,
    PLAYER_SPEED, BULLET_SPEED, ENEMY_SPEED_MIN, ENEMY_SPEED_MAX,
    POWERUP_SPEED, DOUBLE_SHOT_OFFSET, CYAN, WHITE,
)

_image_cache = {}
_POWERUP_BADGE_KEY = ("powerup_badge", 26, 22)


def load_frame(name, frame=None, scale=1):
    """assets/ 의 그림 name 에서 frame=(x, y, 가로, 세로) 칸 하나를 잘라 scale로 키운다.

    frame 이 None 이면 그림 전체. 픽셀 그림이라 부드럽게 하지 않고 픽셀 그대로 키운다.
    같은 그림은 한 번만 만들어 두고 다시 쓴다. pygame.display.set_mode() 다음에 불러야 한다.
    """
    key = (name, frame, scale)
    if key not in _image_cache:
        image = pygame.image.load(os.path.join(ASSET_DIR, name)).convert_alpha()
        if frame is not None:
            image = image.subsurface(pygame.Rect(frame))
        w, h = image.get_size()
        _image_cache[key] = pygame.transform.scale(image, (w * scale, h * scale))
    return _image_cache[key]


def get_powerup_badge_surface():
    """'P' 파워업 캡슐 이미지를 한 번만 만들어 _image_cache 에 저장하고 재사용한다."""
    if _POWERUP_BADGE_KEY not in _image_cache:
        surface = pygame.Surface((26, 26), pygame.SRCALPHA)
        pygame.draw.circle(surface, CYAN, (13, 13), 12)
        pygame.draw.circle(surface, WHITE, (13, 13), 12, 2)
        font = pygame.font.Font(None, 22)
        label = font.render("P", True, (0, 20, 40))
        surface.blit(label, label.get_rect(center=(13, 14)))
        _image_cache[_POWERUP_BADGE_KEY] = surface
    return _image_cache[_POWERUP_BADGE_KEY]


class Background:
    """아래로 천천히 흐르는 사막 배경 + 조금 더 빨리 흐르는 구름."""

    def __init__(self):
        self.ground = load_frame(BACKGROUND_IMAGE, scale=BACKGROUND_SCALE)
        self.clouds = load_frame(CLOUDS_IMAGE, scale=BACKGROUND_SCALE)
        self.x = (WIDTH - self.ground.get_width()) // 2  # 가운데 맞춤
        self.ground_y = 0
        self.clouds_y = 0

    def update(self):
        self.ground_y = (self.ground_y + BACKGROUND_SPEED) % self.ground.get_height()
        self.clouds_y = (self.clouds_y + CLOUDS_SPEED) % (HEIGHT + self.clouds.get_height())

    def draw(self, screen):
        # 같은 그림을 위아래로 이어 붙여 끊김 없이 반복한다.
        screen.blit(self.ground, (self.x, self.ground_y))
        screen.blit(self.ground, (self.x, self.ground_y - self.ground.get_height()))
        screen.blit(self.clouds, (self.x, self.clouds_y - self.clouds.get_height()))


class Player(pygame.sprite.Sprite):
    """화면 아래쪽에서 좌우로 움직이는 플레이어 비행기."""

    def __init__(self):
        super().__init__()
        self.image = load_frame(*PLAYER_FRAME)
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 10))
        self.speed = PLAYER_SPEED

    def update(self, keys):
        """매 프레임 한 번 불린다. keys 는 pygame.key.get_pressed() 의 결과."""
        direction = self._read_direction(keys)
        self._move(direction)
        self._keep_in_screen()

    def _read_direction(self, keys):
        """눌린 방향키를 방향 값으로 바꾼다: 왼쪽 -1, 정지 0, 오른쪽 +1. 둘 다 누르면 0."""
        return keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]

    def _move(self, direction):
        """방향 값(-1, 0, +1)만큼 좌우 이동한다."""
        self.rect.x += direction * self.speed

    def _keep_in_screen(self):
        """화면 왼쪽·오른쪽 끝 밖으로 나갔으면 끝에 맞춰 되돌린다."""
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH

    def shoot(self):
        """플레이어 위쪽 가운데에서 출발하는 총알 하나를 만들어 돌려준다."""
        return Bullet(self.rect.centerx, self.rect.top)

    def shoot_double(self):
        """더블 샷 상태일 때 좌우로 나란히 나가는 총알 두 개를 돌려준다."""
        return (
            Bullet(self.rect.centerx - DOUBLE_SHOT_OFFSET, self.rect.top),
            Bullet(self.rect.centerx + DOUBLE_SHOT_OFFSET, self.rect.top),
        )


class Bullet(pygame.sprite.Sprite):
    """플레이어가 쏜 총알. 위로 날아간다."""

    def __init__(self, x, y):
        super().__init__()
        self.image = load_frame(*BULLET_FRAME)
        self.rect = self.image.get_rect(midbottom=(x, y))

    def update(self):
        """매 프레임 한 번 불린다. BULLET_SPEED 만큼 위로 움직이고, 화면 위로 완전히 나가면 없앤다."""
        self.rect.y -= BULLET_SPEED
        if self.rect.bottom < 0:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    """화면 위에서 나타나 아래로 내려오는 적. 세 종류 중 하나가 무작위로 나온다."""

    def __init__(self, speed_bonus=0):
        super().__init__()
        self.image = load_frame(*random.choice(ENEMY_FRAMES))
        x = random.randint(0, WIDTH - self.image.get_width())
        self.rect = self.image.get_rect(bottomleft=(x, 0))
        self.base_speed = random.randint(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)
        self.speed = self.base_speed + speed_bonus

    def update(self):
        self.rect.y += self.speed


class PowerUp(pygame.sprite.Sprite):
    """적 처치 시 일정 확률로 떨어지는 더블 샷 파워업 아이템."""

    def __init__(self, center_pos):
        super().__init__()
        self.image = get_powerup_badge_surface()
        self.rect = self.image.get_rect(center=center_pos)

    def update(self):
        """아래로 떨어지며 화면 아래로 벗어나면 제거된다."""
        self.rect.y += POWERUP_SPEED
        if self.rect.top > HEIGHT:
            self.kill()
