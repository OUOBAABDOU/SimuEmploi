"""Sauvegarde et vérification de la base PostgreSQL du catalogue.

Usage depuis n'importe quel dossier, pg_dump/pg_restore de PostgreSQL 16
dans le PATH (ou PG_BIN pointant vers le dossier bin) :

    python tools/backup_database.py backup  --output sauvegardes/
    python tools/backup_database.py verify  --file sauvegardes/simuemploi-AAAAMMJJ-HHMM.dump
    python tools/backup_database.py restore --file sauvegardes/....dump --database simuemploi

DATABASE_URL est requise pour backup/restore ; pour verify seul, --file suffit.
La restauration cible doit être une base dédiée et vide : le script refuse
une base portant déjà des tables catalogue.
"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlparse


def pg_tool(name: str) -> str:
    override = os.environ.get("PG_BIN", "").strip()
    if override:
        candidate = Path(override) / (name + (".exe" if os.name == "nt" else ""))
        if candidate.exists():
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    default = Path(r"C:\Program Files\PostgreSQL\16\bin") / (name + ".exe")
    if default.exists():
        return str(default)
    raise SystemExit(f"{name} introuvable : installer PostgreSQL 16 ou définir PG_BIN.")


def connect_args(database_url: str) -> list[str]:
    parsed = urlparse(database_url.replace("postgresql+psycopg://", "postgresql://"))
    if not parsed.hostname:
        raise SystemExit("DATABASE_URL invalide.")
    args = [
        "-h",
        parsed.hostname,
        "-p",
        str(parsed.port or 5432),
        "-U",
        unquote(parsed.username or "postgres"),
        "-d",
        parsed.path.lstrip("/"),
    ]
    if parsed.password:
        os.environ["PGPASSWORD"] = unquote(parsed.password)
    return args


def cmd_backup(args: argparse.Namespace) -> int:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        print("DATABASE_URL est requis.", file=sys.stderr)
        return 2
    target = Path(args.output)
    target.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    output = target / f"simuemploi-{stamp}.dump"
    cmd = [pg_tool("pg_dump"), "-Fc", *connect_args(url), "-f", str(output)]
    subprocess.run(cmd, check=True)
    print(output)
    return cmd_verify(argparse.Namespace(file=str(output)))


def cmd_verify(args: argparse.Namespace) -> int:
    listing = subprocess.run(
        [pg_tool("pg_restore"), "--list", args.file], capture_output=True, text=True, check=True
    )
    tables = []
    for line in listing.stdout.splitlines():
        if "TABLE DATA" in line:
            parts = line.split()
            idx = parts.index("DATA")
            tables.append(parts[idx + 2])
    print(f"Archive lisible : {args.file}")
    print("Contenu :", ", ".join(sorted(set(tables))) or "aucune table")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        print("DATABASE_URL est requis.", file=sys.stderr)
        return 2
    if args.database:
        parsed = urlparse(url)
        url = parsed._replace(path="/" + args.database).geturl()
    if not Path(args.file).is_file():
        print("Fichier de sauvegarde introuvable.", file=sys.stderr)
        return 2
    subprocess.run([pg_tool("pg_restore"), "--list", args.file], check=True, capture_output=True)
    # Refuse to restore into a database that already holds catalog tables.
    check = subprocess.run(
        [
            pg_tool("psql"),
            *connect_args(url),
            "-tAc",
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_name IN ('catalog_scenarios','catalog_publications')",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    if check.stdout.strip() not in {"", "0"}:
        print(
            "La base cible contient déjà des tables catalogue : utilisez une base vide "
            "ou une restauration à l'intérieur d'une transaction dédiée.",
            file=sys.stderr,
        )
        return 2
    cmd = [
        pg_tool("pg_restore"),
        "--clean",
        "--if-exists",
        "--no-owner",
        *connect_args(url),
        args.file,
    ]
    subprocess.run(cmd, check=True)
    print("Restauration terminée sur", urlparse(url).path.lstrip("/"))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_backup = sub.add_parser("backup", help="Créer un dump compressé daté")
    p_backup.add_argument("--output", default="sauvegardes")
    p_backup.set_defaults(func=cmd_backup)
    p_verify = sub.add_parser("verify", help="Vérifier qu'une archive est lisible")
    p_verify.add_argument("--file", required=True)
    p_verify.set_defaults(func=cmd_verify)
    p_restore = sub.add_parser("restore", help="Restaurer une archive sur une base vide")
    p_restore.add_argument("--file", required=True)
    p_restore.add_argument("--database", help="base cible (défaut : celle de DATABASE_URL)")
    p_restore.set_defaults(func=cmd_restore)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
