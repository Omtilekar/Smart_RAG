"""Run the 50-row exposed DEV chunking comparison without touching frozen artifacts."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.compare_chunk_strategies_dev import main

if __name__=='__main__':
    main([f'cand-B-{n:03}' for n in range(1,51)], ROOT/'reports/chunking_ablation_dev_50_2026_12_01.json')
