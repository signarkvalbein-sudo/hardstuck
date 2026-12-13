"""Timer og Cooldown. Brukes av spilleren, evnene, fiendene og bossen.

I stedet for å skrive «self.noe_tid -= dt» og «if self.noe_tid <= 0» mange
steder, samler vi det i én liten klasse.
"""


class Timer:
    """Teller ned fra duration til 0."""

    def __init__(self, duration):
        self.duration = duration
        self.time_left = 0.0
        self.started = False

    def start(self, duration=None):
        """Starter på nytt. Man kan gi en annen lengde denne ene gangen."""
        if duration is not None:
            self.duration = duration
        self.time_left = self.duration
        self.started = True

    def stop(self):
        self.time_left = 0.0
        self.started = False

    def update(self, dt):
        if self.time_left > 0:
            self.time_left -= dt
            if self.time_left < 0:
                self.time_left = 0.0

    def active(self):
        """Teller den ned nå?"""
        return self.time_left > 0

    def done(self):
        """Har den blitt startet og telt helt ned?"""
        return self.started and self.time_left <= 0

    def progress(self):
        """Fra 0.0 (nettopp startet) til 1.0 (ferdig)."""
        if self.duration <= 0:
            return 1.0
        return 1.0 - self.time_left / self.duration


class Cooldown(Timer):
    """En Timer der vi bryr oss om når noe kan brukes igjen.

    Arver alt fra Timer og legger bare til ready(). Det viser at arv lar oss
    gjenbruke kode og bare legge til det som er nytt.
    """

    def ready(self):
        return not self.active()
