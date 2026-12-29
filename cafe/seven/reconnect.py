"""Rehydrate the first applied control tick for each earlier supervised trial.
Only relative tick and pairing key travel to the replacement worker.
"""
import json
from pathlib import Path
from .bridge import Mail
from .server import run

if __name__=='__main__':
    earlier=json.loads(Path('seven/activation.json').read_text())
    Mail.paired={(i,law):tick for i,law,tick in earlier}
    run()
