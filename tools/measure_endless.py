"""Compatibility entry point for the current five-character balance measurements."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.measure_balance import main


if __name__=='__main__':main()
