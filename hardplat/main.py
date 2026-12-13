"""Start spillet herfra: python main.py"""
import os
from game import Game

os.chdir(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    Game().run()