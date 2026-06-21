import argparse
from dotenv import load_dotenv
load_dotenv()

from app.pipeline import Pipeline
from app.providers import MockMedGemmaProvider
from app.store import ReviewStore
from app.export import ExportWriter


def main():
    parser = argparse.ArgumentParser(description="MedGemma Prescription Review Pipeline")
    parser.add_argument("--input", "-i", default="fixtures/images",
                        help="Folder of prescription files (default: fixtures/images)")
    parser.add_argument("--db", default="data/reviews.db",
                        help="SQLite database path (default: data/reviews.db)")
    parser.add_argument("--template", default="extraction_v1.txt",
                        help="Prompt template name (default: extraction_v1.txt)")
    parser.add_argument("--provider", choices=["mock", "google"], default="mock",
                        help="Inference backend: mock (default), google (Google AI Studio)")
    parser.add_argument("--google-api-key", default=None, metavar="KEY",
                        help="Google AI Studio API key for google provider (overrides GOOGLE_API_KEY env var)")
    parser.add_argument("--export-json", metavar="PATH",
                        help="Export results to a JSON file")
    parser.add_argument("--export-csv", metavar="PATH",
                        help="Export results to a CSV file")
    args = parser.parse_args()

    store = ReviewStore(db_path=args.db)

    if args.provider == "google":
        from app.providers.google_gemma_provider import GoogleGemmaProvider
        provider = GoogleGemmaProvider(api_key=args.google_api_key)
    else:
        provider = MockMedGemmaProvider()

    pipeline = Pipeline(provider=provider, store=store, prompt_template=args.template)

    print(f"\nInput   : {args.input}")
    print(f"DB      : {args.db}")
    print(f"Template: {args.template}")
    print(f"Provider: {args.provider}")
    print("-" * 55)

    records = pipeline.run_folder(args.input)

    print("-" * 55)
    print(f"Done. {len(records)} record(s) saved to {args.db}\n")

    if args.export_json:
        path = ExportWriter().export_json(records, args.export_json)
        print(f"JSON exported -> {path}")

    if args.export_csv:
        path = ExportWriter().export_csv(records, args.export_csv)
        print(f"CSV  exported -> {path}")


if __name__ == "__main__":
    main()
