import math
import os
import random
import sys
import time
from typing import ClassVar

import pygame as pg

WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta: ClassVar[dict[int, tuple[int, int]]] = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs: ClassVar[dict[tuple[int, int], pg.Surface]] = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    poses: ClassVar[dict[int, pg.Surface]] = {
        num: pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        for num in range(10)
    }
    HAPPY_FRAMES = 20

    def __init__(self, xy: tuple[int, int]) -> None:
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.dire = (5, 0)
        self.img = self.imgs[self.dire]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.happy_frames = 0

    def change_img(self, num: int, screen: pg.Surface) -> None:
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        pose = self.poses[num]
        screen.blit(pose, pose.get_rect(center=self.rct.center))

    def update(self, key_lst: pg.key.ScancodeWrapper, screen: pg.Surface) -> None:
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in self.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        if sum_mv != [0, 0]:
            self.dire = (sum_mv[0], sum_mv[1])
            self.img = self.imgs[self.dire]
            self.rct = self.img.get_rect(center=self.rct.center)
        self.rct.move_ip(sum_mv)
        self.rct.clamp_ip(screen.get_rect())

        if self.happy_frames > 0:
            self.change_img(6, screen)
            self.happy_frames -= 1
        else:
            screen.blit(self.img, self.rct)


class Beam:
    """こうかとんが発射するビーム。"""

    image = pg.image.load("fig/beam.png")

    def __init__(self, bird: Bird) -> None:
        """最後に向いた方向へ、こうかとんの前方から発射する。"""
        self.vx, self.vy = bird.dire
        angle = math.degrees(math.atan2(-self.vy, self.vx))
        self.img = pg.transform.rotozoom(self.image, angle, 1.0)
        self.rct = self.img.get_rect(center=(
            bird.rct.centerx + bird.rct.width * self.vx // 5,
            bird.rct.centery + bird.rct.height * self.vy // 5,
        ))

    def update(self, screen: pg.Surface) -> None:
        """ビームを進め、画面に見えている部分を描画する。"""
        self.rct.move_ip(self.vx, self.vy)
        if screen.get_rect().colliderect(self.rct):
            screen.blit(self.img, self.rct)


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int) -> None:
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2 * rad, 2 * rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        # 開始直後にこうかとんと重ならないよう、爆弾は画面の右半分に配置する。
        self.rct.center = random.randint(WIDTH // 2, WIDTH - rad), random.randint(rad, HEIGHT - rad)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface) -> None:
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct.move(self.vx, self.vy))
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Explosion:
    """撃ち落とした位置に短時間だけ表示する爆発。"""

    image = pg.image.load("fig/explosion.gif")
    frames = (image, pg.transform.flip(image, True, True))
    DURATION = 24
    FRAME_INTERVAL = 6

    def __init__(self, center: tuple[int, int]) -> None:
        """爆弾の中心に爆発を配置する。"""
        self.rct = self.image.get_rect(center=center)
        self.life = self.DURATION

    def update(self, screen: pg.Surface) -> None:
        """6フレームごとに画像を切り替え、表示時間を1フレーム減らす。"""
        elapsed = self.DURATION - self.life
        frame = self.frames[(elapsed // self.FRAME_INTERVAL) % len(self.frames)]
        screen.blit(frame, self.rct)
        self.life -= 1


class Score:
    """撃ち落とした爆弾の数を画面左下に表示する。"""

    def __init__(self) -> None:
        """青い文字で0点から表示を始める。"""
        self.value = 0
        self.font = pg.font.Font(None, 50)
        self.color = (0, 0, 255)
        self.center = (100, HEIGHT - 50)

    def update(self, screen: pg.Surface) -> None:
        """現在のスコアを描画する。"""
        text = self.font.render(f"Score: {self.value}", True, self.color)
        screen.blit(text, text.get_rect(center=self.center))


class PauseScreen:
    """一時停止中に再開方法を表示する。"""

    def __init__(self) -> None:
        font = pg.font.Font(None, 50)
        text = font.render("Paused - Press P to resume", True, (255, 255, 255))
        self.image = pg.Surface((text.get_width() + 48, text.get_height() + 32))
        self.image.fill((20, 25, 35))
        self.image.blit(text, (24, 16))

    def draw(self, screen: pg.Surface) -> None:
        screen.blit(self.image, self.image.get_rect(center=screen.get_rect().center))


def main() -> None:
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    beams = []
    explosions = []
    score = Score()
    pause_screen = PauseScreen()
    paused = False
    clock = pg.time.Clock()
    while True:
        shots = 0
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_p:
                    paused = not paused
                    shots = 0
                elif event.key == pg.K_SPACE and not paused:
                    shots += 1
        if paused:
            pause_screen.draw(screen)
            pg.display.update()
            clock.tick(50)
            continue
        screen.blit(bg_img, (0, 0))
        # 同じフレームに移動と発射があれば、更新後の向きで発射する。
        bird.update(pg.key.get_pressed(), screen)
        beams.extend(Beam(bird) for _ in range(shots))

        for index, beam in enumerate(beams):
            hit = next((bomb for bomb in bombs if beam.rct.colliderect(bomb.rct)), None)
            if hit is not None:
                # 1発で消えるのは最初に当たった爆弾だけ。
                explosions.append(Explosion(hit.rct.center))
                bombs.remove(hit)
                beams[index] = None
                score.value += 1
                bird.happy_frames = Bird.HAPPY_FRAMES
        beams = [beam for beam in beams if beam is not None]

        if any(bird.rct.colliderect(bomb.rct) for bomb in bombs):
            # ゲームオーバー時に，こうかとん画像を切り替え，1秒間表示させる
            screen.blit(bg_img, (0, 0))
            bird.change_img(8, screen)
            score.update(screen)
            font = pg.font.Font(None, 80)
            text = font.render("Game Over", True, (255, 0, 0))
            screen.blit(text, text.get_rect(center=screen.get_rect().center))
            pg.display.update()
            time.sleep(1)
            return

        for beam in beams:
            beam.update(screen)
        beams = [beam for beam in beams if screen.get_rect().colliderect(beam.rct)]
        for bomb in bombs:
            bomb.update(screen)
        for explosion in explosions:
            explosion.update(screen)
        explosions = [explosion for explosion in explosions if explosion.life > 0]
        score.update(screen)
        pg.display.update()
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
