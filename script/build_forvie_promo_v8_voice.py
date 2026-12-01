"""Narrate the longer home-to-outdoor Forvie comic."""

import sys

import build_forvie_promo_v5 as narrator
import build_forvie_promo_v8 as film


def main() -> None:
    narrator.visual = film
    narrator.FPS = film.FPS
    narrator.VOICE = film.OUT / "voice-v8"
    narrator.VOICE_SUFFIX = ""
    narrator.LINES = [
        ("01", .3, "A LIFE BEGINS WITH YOUR RHYTHM"),
        ("02", 2.7, "SLEEP. STEPS. HEARTBEATS."),
        ("03", 6.2, "AT HOME, TOUCH AND PLAY"),
        ("04", 9.2, "OUTSIDE, CALL ITS NAME"),
        ("05", 11.5, ""),
        ("06", 13.5, "RUN. RIDE. EXPLORE."),
        ("07", 18.7, "THROUGH NEW PLACES, YOU BOTH GROW"),
        ("08", 24.4, "TOGETHER, BEYOND EVERY HORIZON"),
        ("09", 28.3, "EVERY ADVENTURE COMES HOME"),
        ("10", 32.1, ""),
    ]
    narrator.DURATIONS = {
        "01": 2.3, "02": 2.5, "03": 2.46, "04": 2.32, "05": 1.62,
        "06": 3.2, "07": 2.56, "08": 2.74, "09": 2.7, "10": 3.64,
    }
    narrator.main("v8")


if __name__ == "__main__":
    main()
