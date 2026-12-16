"""Provision one private owner account; never print its password."""

import argparse
from pathlib import Path

from demo_activity import provision

parser = argparse.ArgumentParser()
parser.add_argument(
    "--rotate",
    action="store_true",
    help="Replace the password; restart the demo server afterwards.",
)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2] / ".tooling/demo"
path = provision(root, rotate=args.rotate)
print(f"Identifiants privés conservés dans : {path}")
print("Aucun mot de passe affiché ni publié. Redémarrer le serveur après une rotation.")
