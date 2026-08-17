"""
Data download helper script.
Downloads the Fake and Real News dataset.

Usage:
    python data/download_data.py
"""

import os


def main():
    print("=" * 60)
    print("Fake News Dataset Download Instructions")
    print("=" * 60)
    print()
    print("Option 1: Kaggle Dataset (Recommended)")
    print("-" * 40)
    print("1. Go to: https://www.kaggle.com/clmentbisaillon/fake-and-real-news-dataset")
    print("2. Download 'Fake.csv' and 'True.csv'")
    print(f"3. Place them in: {os.path.join(os.path.dirname(__file__))}")
    print()
    print("Option 2: Using Kaggle CLI")
    print("-" * 40)
    print("pip install kaggle")
    print("kaggle datasets download -d clmentbisaillon/fake-and-real-news-dataset")
    print(f"Unzip to: {os.path.dirname(__file__)}")
    print()
    print("Option 3: Use synthetic data (for demo)")
    print("-" * 40)
    print("The training script will automatically generate synthetic data")
    print("if no CSV files are found. Just run: python -m backend.model.train")
    print()
    print("Expected data directory structure:")
    print(f"  {os.path.dirname(__file__)}/")
    print("  ├── Fake.csv")
    print("  └── True.csv")
    print()


if __name__ == "__main__":
    main()