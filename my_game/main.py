import os
import random
import sys
import pygame

# Размеры окна и границы дороги
WIDTH = 800
HEIGHT = 600
ROAD_TOP = 158
ROAD_BOTTOM = 442
ROAD_MID = 300

# Границы камеры (дальше них экран начинает прокручиваться)
CAM_LEFT = 200
CAM_RIGHT = 500

# Папка, где лежит этот файл (чтобы точно найти картинки)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_image(name):
    """Загружает картинку из папки с игрой."""
    path = os.path.join(BASE_DIR, name)
    return pygame.image.load(path).convert_alpha()


def colorize(frames, color):
    """Перекрашивает кадры машины, накладывая цветовой фильтр."""
    result = []
    for img in frames:
        copy = img.copy()
        copy.fill(color, special_flags=pygame.BLEND_RGB_MULT)
        result.append(copy)
    return result


# -------------------- КЛАСС ИГРОКА --------------------
class Player:
    def __init__(self):
        # Загружаем 4 кадра анимации (едет вправо)
        self.frames_right = [
            load_image("car1.png"),
            load_image("car2.png"),
            load_image("car3.png"),
            load_image("car4.png"),
        ]
        # Отзеркаливаем те же кадры для езды влево
        self.frames_left = []
        for img in self.frames_right:
            self.frames_left.append(pygame.transform.flip(img, True, False))

        self.image = self.frames_right[0]
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT // 2))

        self.direction = "right"
        self.frame = 0
        self.anim_timer = 0

        self.boost = False
        self.cooldown = 0  # защита, чтобы один удар не считался 10 раз подряд
        self.knock_x = 0.0  # отскок после удара по X
        self.knock_y = 0.0  # отскок после удара по Y

    def update(self):
        keys = pygame.key.get_pressed()

        # Ускорение на Shift
        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            self.boost = True
            speed = 7
        else:
            self.boost = False
            speed = 5

        # Движение по кнопкам
        vx = 0
        vy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            vx = -speed
            self.direction = "left"
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            vx = speed
            self.direction = "right"
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            vy = -speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            vy = speed

        # Двигаем машину (управление + отскок от удара)
        self.rect.x += int(vx + self.knock_x)
        self.rect.y += int(vy + self.knock_y)

        # Отскок постепенно затухает
        self.knock_x *= 0.85
        self.knock_y *= 0.85

        self.keep_on_road()

        if self.cooldown > 0:
            self.cooldown -= 1

        # Анимация колёс: быстрее при ускорении
        if self.boost:
            delay = 3
        elif vx != 0 or vy != 0:
            delay = 5
        else:
            delay = 12

        self.anim_timer += 1
        if self.anim_timer >= delay:
            self.anim_timer = 0
            self.frame = (self.frame + 1) % 4

        if self.direction == "right":
            self.image = self.frames_right[self.frame]
        else:
            self.image = self.frames_left[self.frame]

    def keep_on_road(self):
        """Не даёт машине выехать за пределы экрана и дороги."""
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH
        if self.rect.top < ROAD_TOP - 18:
            self.rect.top = ROAD_TOP - 18
        if self.rect.bottom > ROAD_BOTTOM + 18:
            self.rect.bottom = ROAD_BOTTOM + 18


# -------------------- КЛАСС ТРАФИКА --------------------
class TrafficCar:
    def __init__(self, base_frames, oncoming):
        self.oncoming = oncoming  # True = встречка, False = попутная

        # Уменьшаем машину до 75% от размера игрока
        small_frames = []
        for img in base_frames:
            w = int(img.get_width() * 0.75)
            h = int(img.get_height() * 0.75)
            small_frames.append(pygame.transform.smoothscale(img, (w, h)))

        # Красим в случайный цвет
        colors = [
            (255, 120, 120),  # красный
            (120, 255, 120),  # зелёный
            (120, 180, 255),  # синий
            (255, 220, 100),  # жёлтый
            (220, 130, 255),  # фиолетовый
        ]
        colored = colorize(small_frames, random.choice(colors))

        # Если встречка — разворачиваем влево
        if self.oncoming:
            self.frames = []
            for img in colored:
                self.frames.append(pygame.transform.flip(img, True, False))
        else:
            self.frames = colored

        self.frame = random.randint(0, 3)
        self.image = self.frames[self.frame]
        self.rect = self.image.get_rect()
        self.anim_timer = 0

        self.spawn(first_time=True)

    def get_y_limits(self):
        """Верхняя полоса для встречки, нижняя для попутных."""
        half_h = self.rect.height // 2
        if self.oncoming:
            return ROAD_TOP + 8 + half_h, ROAD_MID - 8 - half_h
        else:
            return ROAD_MID + 8 + half_h, ROAD_BOTTOM - 8 - half_h

    def spawn(self, first_time=False, side=None):
        """Создаёт машину в случайной точке за экраном."""
        y_min, y_max = self.get_y_limits()
        y = random.randint(y_min, y_max)

        if side is None:
            side = "right" if self.oncoming else "left"

        if first_time:
            x = random.randint(0, WIDTH)
        elif side == "right":
            x = WIDTH + random.randint(60, 400)
        else:
            x = -random.randint(60, 400)

        self.pos_x = float(x)
        self.rect.center = (x, y)
        self.target_y = y
        self.slow = 1.0  # коэффициент замедления после аварии
        self.lane_timer = random.randint(60, 240)

        if self.oncoming:
            self.speed = random.uniform(3, 7)
        else:
            self.speed = random.uniform(1.5, 4)

    def update(self):
        # Движение по X
        if self.oncoming:
            self.pos_x -= self.speed * self.slow
        else:
            self.pos_x += self.speed * self.slow
        self.rect.centerx = round(self.pos_x)

        # Постепенно возвращаем обычную скорость после удара
        self.slow += (1.0 - self.slow) * 0.02

        # Случайное перестроение по полосе
        self.lane_timer -= 1
        if self.lane_timer <= 0:
            y_min, y_max = self.get_y_limits()
            self.target_y = random.randint(y_min, y_max)
            self.lane_timer = random.randint(90, 300)

        if self.rect.centery < self.target_y:
            self.rect.centery += 1
        elif self.rect.centery > self.target_y:
            self.rect.centery -= 1

        # Анимация
        self.anim_timer += 1
        if self.anim_timer >= 6:
            self.anim_timer = 0
            self.frame = (self.frame + 1) % 4
            self.image = self.frames[self.frame]

        # Если машина уехала далеко за экран — возвращаем её
        if self.oncoming:
            if self.rect.right < -20 or self.rect.left > WIDTH + 600:
                self.spawn(side="right")
        else:
            if self.rect.left > WIDTH + 20:
                self.spawn(side="left")
            elif self.rect.right < -600:
                self.spawn(side="right")


# -------------------- ЗАПУСК ИГРЫ --------------------
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
world = pygame.Surface((WIDTH, HEIGHT))  # отдельный слой, чтобы удобно трясти экран
pygame.display.set_caption("Гонки на Pygame")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 22, bold=True)

# Создаём игрока и 6 машин трафика (3 встречных, 3 попутных)
player = Player()
traffic = []
for i in range(6):
    is_oncoming = (i % 2 == 0)
    car = TrafficCar(player.frames_right, is_oncoming)
    traffic.append(car)

hits = 0
road_offset = 0
shake_timer = 0

# -------------------- ГЛАВНЫЙ ЦИКЛ --------------------
running = True
while running:
    # 1. События (выход из игры)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # 2. Обновляем игрока и трафик
    player.update()
    for car in traffic:
        car.update()

    # 3. Проверяем столкновения (немного уменьшаем хитбокс для честности)
    player_box = player.rect.inflate(-14, -14)
    for car in traffic:
        car_box = car.rect.inflate(-10, -10)
        if player_box.colliderect(car_box):
            # Определяем, с какой стороны удар, чтобы оттолкнуть игрока
            dx = player.rect.centerx - car.rect.centerx
            dy = player.rect.centery - car.rect.centery

            if abs(dx) >= abs(dy):
                sx = 1 if dx >= 0 else -1
                sy = 0
            else:
                sx = 0
                sy = 1 if dy >= 0 else -1

            player.rect.x += sx * 8
            player.rect.y += sy * 8
            player.keep_on_road()

            # Засчитываем удар, если прошёл кулдаун
            if player.cooldown == 0:
                hits += 1
                player.cooldown = 35
                player.knock_x = sx * 7
                player.knock_y = sy * 5
                car.slow = 0.25
                shake_timer = 14

    # 4. Прокрутка камеры (если игрок доехал до границы камеры)
    shift_x = 0
    if player.rect.centerx > CAM_RIGHT:
        shift_x = player.rect.centerx - CAM_RIGHT
    elif player.rect.centerx < CAM_LEFT:
        shift_x = player.rect.centerx - CAM_LEFT

    if shift_x != 0:
        player.rect.centerx -= shift_x
        for car in traffic:
            car.pos_x -= shift_x
            car.rect.centerx = round(car.pos_x)
        road_offset -= shift_x

    # Движение разметки на дороге
    if player.boost:
        road_offset -= 9
    else:
        road_offset -= 6
    road_offset = road_offset % 100

    if shake_timer > 0:
        shake_timer -= 1

    # 5. Отрисовка всего на слой world
    world.fill((75, 140, 65))  # зелёная трава
    pygame.draw.rect(world, (60, 64, 72), (0, 150, WIDTH, 300))  # асфальт
    pygame.draw.rect(world, (220, 220, 220), (0, 150, WIDTH, 8))  # верхняя линия
    pygame.draw.rect(world, (220, 220, 220), (0, 442, WIDTH, 8))  # нижняя линия

    # Жёлтая прерывистая разметка по центру
    for i in range(-1, 10):
        x = i * 100 + road_offset
        pygame.draw.rect(world, (240, 200, 60), (x, ROAD_MID - 5, 50, 10))

    # Рисуем машины трафика и игрока
    for car in traffic:
        world.blit(car.image, car.rect)
    world.blit(player.image, player.rect)

    # Переносим world на экран (со смещением, если сейчас тряска)
    if shake_timer > 0:
        ox = random.randint(-6, 6)
        oy = random.randint(-6, 6)
    else:
        ox = 0
        oy = 0

    screen.fill((75, 140, 65))
    screen.blit(world, (ox, oy))

    # Интерфейс (счётчик и надпись TURBO)
    info = f"Столкновения: {hits}   |   Shift - ускорение   |   Esc - выход"
    screen.blit(font.render(info, True, (255, 255, 255)), (15, 15))
    if player.boost:
        screen.blit(font.render("TURBO!", True, (255, 210, 60)), (15, 50))

    pygame.display.flip()
    clock.tick(60)  # 60 кадров в секунду

pygame.quit()
sys.exit()
