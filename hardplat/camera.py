"""Camera: bestemmer hvilken del av banen som vises på skjermen."""
import config


class Camera:
    def __init__(self, level_width, level_height):
        self.x = 0.0
        self.y = 0.0
        self.shake_x = 0.0    # skjermristing legges oppå (settes av Game)
        self.shake_y = 0.0
        self.level_width = level_width
        self.level_height = level_height

    def target_for(self, rect):
        """Hvor kameraet vil være for at rect skal stå midt på skjermen."""
        target_x = rect.centerx - config.SCREEN_W / 2
        target_y = rect.centery - config.SCREEN_H / 2
        return target_x, target_y

    def follow(self, rect, dt):
        """Flytter kameraet en del av veien mot målet hver frame (lerp).

        Hopper kameraet rett til spilleren, rister bildet ved hver liten
        bevegelse. Med lerp glir det etter, som føles roligere.
        """
        target_x, target_y = self.target_for(rect)
        amount = config.CAMERA_SPEED * dt
        if amount > 1:
            amount = 1
        self.x += (target_x - self.x) * amount
        self.y += (target_y - self.y) * amount
        self.clamp()

    def snap_to(self, rect):
        """Hopper rett til rect (brukes ved start og respawn)."""
        self.x, self.y = self.target_for(rect)
        self.clamp()

    def clamp(self):
        """Kameraet skal ikke vise noe utenfor banen."""
        max_x = self.level_width - config.SCREEN_W
        max_y = self.level_height - config.SCREEN_H
        self.x = max(0, min(self.x, max_x))
        self.y = max(0, min(self.y, max_y))

    def offset(self):
        """Kameraposisjonen i hele piksler. Alt tegnes med samme avrunding,
        ellers kan figurer og bakgrunn «dirre» i forhold til hverandre."""
        return round(self.x + self.shake_x), round(self.y + self.shake_y)

    def apply(self, rect):
        """Gjør et rektangel i banen om til et rektangel på skjermen."""
        ox, oy = self.offset()
        return rect.move(-ox, -oy)

    def to_screen(self, x, y):
        ox, oy = self.offset()
        return x - ox, y - oy
