import argparse
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from scipy.stats import ttest_ind, mannwhitneyu, shapiro, spearmanr, pearsonr
import statsmodels.api as sm
import statsmodels.formula.api as smf


# ------------ Utility Functions ------------ #
def check_normality(series):
    stat, p = shapiro(series.dropna())
    return p > 0.05  # True = normal

def run_test(group1, group2):
    if check_normality(group1) and check_normality(group2):
        stat, p = ttest_ind(group1, group2, nan_policy='omit')
        return 't-test', stat, p
    else:
        stat, p = mannwhitneyu(group1, group2, alternative='two-sided')
        return 'Mann-Whitney', stat, p


def run_correlation(x, y):
    if check_normality(x) and check_normality(y):
        r, p = pearsonr(x, y)
        return 'Pearson', r, p
    else:
        r, p = spearmanr(x, y)
        return 'Spearman', r, p


# ------------ Main Analysis ------------ #
def analyze_groups(df, output_dir):
    results = []

    # Comparisons by Sex
    for var in ['Vol_LV', 'Vol_RV', 'Vol_LA', 'Vol_RA',
                'STRAINS_LV', 'STRAINS_RV', 'STRAINS_A',
                'TAT_V', 'TAT_A']:
        males = df[df['Sex'] == 'M'][var]
        females = df[df['Sex'] == 'F'][var]
        test_name, stat, p = run_test(males, females)
        results.append(['Sex', var, test_name, stat, p])

    # Comparisons by Condition
    for var in ['Vol_LV', 'Vol_RV', 'Vol_LA', 'Vol_RA',
                'delta_Vol_LV', 'delta_Vol_RV', 'delta_Vol_LA', 'delta_Vol_RA',
                'STRAINS_V', 'STRAINS_A', 'MAX_STRAINS_V']:
        hf = df[df['Condition'] == 'HF'][var]
        ctrl = df[df['Condition'] == 'C'][var]
        test_name, stat, p = run_test(hf, ctrl)
        results.append(['Condition', var, test_name, stat, p])

    # HF Subtype comparisons
    hf_df = df[df['Condition'] == 'HF']
    for var in ['Vol_LV', 'Vol_RV', 'STRAINS_LV', 'STRAINS_V', 'MAX_STRAINS_LV', 'delta_Vol_LV']:
        W = hf_df[hf_df['HF_type'] == 'W'][var]
        N = hf_df[hf_df['HF_type'] == 'N'][var]
        test_name, stat, p = run_test(W, N)
        results.append(['HF_type', var, test_name, stat, p])

    # Correlations
    for var1, var2 in [('STRAINS_LV', 'Vol_LV'), ('STRAINS_V', 'TAT_V')]:
        x = df[var1]
        y = df[var2]
        method, r, p = run_correlation(x, y)
        results.append(['Correlation', f'{var1} vs {var2}', method, r, p])

    result_df = pd.DataFrame(results, columns=['Group', 'Variable', 'Test', 'Stat', 'P-value'])
    result_csv = os.path.join(output_dir, 'statistical_results.csv')
    result_df.to_csv(result_csv, index=False)
    print(f"Statistical results saved to {result_csv}")


def get_parser():
    parser = argparse.ArgumentParser(description='Run statistical comparisons on cardiac data.')
    parser.add_argument('csv_file', type=str, help='Path to input CSV file.')
    return parser

# ------------ Main Entrypoint ------------ #
def main():
    parser = get_parser()
    args = parser.parse_args()

    df = pd.read_csv(args.csv_file)
    if 'Unnamed: 1' in df.columns:
        df = df.drop(columns=['Unnamed: 1'])

    for col in ['Sex', 'Condition', 'HF_type']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.upper()

    output_dir = os.path.dirname(os.path.abspath(args.csv_file))
    analyze_groups(df, output_dir)


if __name__ == '__main__':
    main()
