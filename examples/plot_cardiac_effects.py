# plot_cardiac_effects.py
"""
Script: plot_cardiac_effects.py
Generates forest plot of Cohen's d and correlation plots.
"""
import argparse
import os
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt


def get_parser():
    parser = argparse.ArgumentParser(
        description='Plot effect sizes and correlations for cardiac metrics'
    )
    parser.add_argument('--posthoc_csv', required=True,
                        help='CSV with posthoc results (group1, group2, cohen_d, pvalue, p-adj-FDR)')
    parser.add_argument('--mesh_corr_csv', required=True,
                        help='CSV with mesh vs activation correlations')
    parser.add_argument('--corr_matrix_csv', required=False,
                        help='CSV of full correlation matrix')
    parser.add_argument('--output_dir', default='.', help='Output directory')
    parser.add_argument('--format', default='png', choices=['png','pdf','svg'])
    parser.add_argument('--dpi', type=int, default=300)
    parser.add_argument('--show', action='store_true')
    return parser


def forest_plot(posthoc, output_dir, fmt, dpi, show):
    # select default comparisons
    df = posthoc[(posthoc['group1']=='M') & (posthoc['group2']=='F') |
                 (posthoc['group1']=='HF') & (posthoc['group2']=='C')]
    df = df.copy()
    df['ci_low'] = df['cohen_d'] - 1.96 * df['cohen_d'].sem()
    df['ci_high'] = df['cohen_d'] + 1.96 * df['cohen_d'].sem()

    plt.figure(figsize=(6,4))
    sns.pointplot(x='cohen_d', y='Outcome', data=df, join=False)
    for _, row in df.iterrows():
        plt.plot([row['ci_low'], row['ci_high']], [row['Outcome']]*2, '-o')
    plt.axvline(0, color='gray', linestyle='--')
    plt.title("Effect sizes (Cohen's d)")
    outfile = os.path.join(output_dir, f'forest_cohensd.{fmt}')
    plt.savefig(outfile, dpi=dpi)
    if show: plt.show()
    plt.close()


def mesh_activation_plots(mesh_csv, output_dir, fmt, dpi, show):
    df = pd.read_csv(mesh_csv)
    for idx, row in df.iterrows():
        plt.figure()
        sns.regplot(x=row['Mesh'], y=row['Activation'], data=df)
        plt.title(f"{row['Mesh']} vs {row['Activation']} (r={row['R']:.2f})")
        outfile = os.path.join(output_dir, f'scatter_{row["Mesh"]}.png')
        plt.savefig(outfile, dpi=dpi)
        if show: plt.show()
        plt.close()


def correlation_heatmap(corr_csv, output_dir, fmt, dpi, show):
    corr = pd.read_csv(corr_csv, index_col=0)
    plt.figure(figsize=(8,6))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='vlag', center=0)
    plt.title('Correlation Matrix')
    outfile = os.path.join(output_dir, f'heatmap_correlation.{fmt}')
    plt.savefig(outfile, dpi=dpi)
    if show: plt.show()
    plt.close()


def main():
    args = get_parser().parse_args()
    os.makedirs(args.output_dir, exist_ok=True)
    posthoc = pd.read_csv(args.posthoc_csv)

    forest_plot(posthoc, args.output_dir, args.format, args.dpi, args.show)
    mesh_activation_plots(args.mesh_corr_csv, args.output_dir, args.format, args.dpi, args.show)
    # correlation_heatmap(args.corr_matrix_csv, args.output_dir, args.format, args.dpi, args.show)

if __name__ == '__main__':
    main()
