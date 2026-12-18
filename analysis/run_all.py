"""Reproduce all results with one command: python analysis/run_all.py

Runs every script in order (self-checks, models, figures) and ends with the Holm-corrected main results.
Figures are saved to figures/ without opening plot windows.
"""
import runpy
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use('Agg')  # save figures only; plt.show() in the scripts then does nothing
warnings.filterwarnings('ignore', message='FigureCanvasAgg is non-interactive')  # that no-op's warning

ANALYSIS = Path(__file__).resolve().parent
SCRIPTS = [
    'sleep_data.py',                                    # data pipeline self-checks and sample sizes
    'rq1_models.py', 'rq1_visualization.py',
    'rq2_models.py', 'rq2_visualizations.py',
    'rq3_models.py', 'rq3_visualization.py',
    'rq4_models.py', 'rq4_visualizations.py',
    'results_summary.py',                               # last, so the main results table ends the output
]

if __name__ == '__main__':
    start = time.time()
    for script in SCRIPTS:
        print(f'\n{"=" * 80}\n{script}\n{"=" * 80}', flush=True)
        runpy.run_path(str(ANALYSIS / script), run_name='__main__')
    print(f'\nAll {len(SCRIPTS)} scripts finished in {time.time() - start:.0f} s. Figures are in figures/.')
