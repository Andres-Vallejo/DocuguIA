"""Small, offline-first CLI. Network is used only by an explicit Gemini query."""
import argparse
import json
from pathlib import Path

from .config import Settings


def main():
    parser = argparse.ArgumentParser(prog='docuguia')
    commands = parser.add_subparsers(dest='command', required=True)
    serve = commands.add_parser('serve', help='Start the local application')
    serve.add_argument('--port', type=int, default=8765)
    commands.add_parser('doctor', help='Check local storage without exposing credentials')
    evaluate = commands.add_parser('evaluate', help='Evaluate fictional documents, without an API')
    evaluate.add_argument('--output', type=Path, default=Path('evaluation/results-v03.json'))
    args = parser.parse_args()
    if args.command == 'serve':
        import uvicorn
        uvicorn.run('app.main:app', host='127.0.0.1', port=args.port, access_log=False)
    elif args.command == 'doctor':
        from .store import Store
        settings = Settings()
        store = Store(settings.db)
        import shutil
        print(json.dumps({**store.diagnostics(), 'data_dir': str(settings.data_dir),
                          'libreoffice_available': bool(shutil.which('soffice') or shutil.which('libreoffice')),
                          'api_called': False}, ensure_ascii=False, indent=2))
    else:
        from evaluation.benchmark import evaluate
        report = evaluate()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({k: v for k, v in report.items() if k != 'cases'}, ensure_ascii=False, indent=2))
        raise SystemExit(0 if report['passed'] == report['total'] else 1)


if __name__ == '__main__':
    main()
