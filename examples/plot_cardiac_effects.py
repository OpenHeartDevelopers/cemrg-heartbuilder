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
from matplotlib.lines import Line2D

from plot_cardiac_distributions import METRICS_DICT

LARGE_EFFECT_COLOUR = 'green'
LARGE_EFFECT_THRESHOLD = 0.6
SMALL_EFFECT_COLOUR = 'gray'
MARKER_SIZE = 6
P_ADJ_THRESHOLD = 0.05
P_ADJ_FDR_THRESHOLD = 0.15
P_MARKER_OFFSET = 0.12
P_VAL_STR_OFFSET = 0.25

def load_data(path):
    df = pd.read_csv(path)
    return df


def get_parser():
    parser = argparse.ArgumentParser(
        description='Plot effect sizes and correlations for cardiac metrics'
    )
    parser.add_argument('--input-file', '-input-file', help='Input CSV file with raw and derived metrics')
    parser.add_argument('--derived-csv', '-derived_csv', default=None)
    parser.add_argument('--metrics', default=None, help='Comma-separated list of metrics to plot (default set in script)')
    parser.add_argument('--posthoc-csv', required=True, help='CSV with posthoc results (group1, group2, Cohen_d, pvalue, p-adj-FDR)')
    parser.add_argument('--mesh-corr-csv', required=True, help='CSV with mesh vs activation correlations')
    parser.add_argument('--corr-matrix-csv', required=False, help='CSV of full correlation matrix')
    parser.add_argument('--output_dir', default=None, help='Directory to save figures (default: same as CSV)')    
    parser.add_argument('--format', default='png', choices=['png','pdf','svg'])
    parser.add_argument('--dpi', type=int, default=300)
    parser.add_argument('--show', action='store_true')
    return parser

def forest_plot_by_measurement(posthoc, output_dir, fmt='png', dpi=300, show=False, restricted=False):
    df = posthoc.copy()

    # Split groups into sex and condition
    df[['group1_sex', 'group1_condition']] = df['group1'].str.split('_', expand=True)
    df[['group2_sex', 'group2_condition']] = df['group2'].str.split('_', expand=True)

    # Filter relevant comparisons
    df = df[((df['group1_sex'] == 'M') & (df['group2_sex'] == 'F')) |
            ((df['group1_condition'] == 'HF') & (df['group2_condition'] == 'C'))].copy()

    # Drop NaNs and Infs
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=['Cohen_d', 'lower', 'upper'])

    # If restricted: filter for significance
    if restricted:
        df = df[(df['p-adj'] < P_ADJ_THRESHOLD) | (df['p-adj-FDR'] < P_ADJ_FDR_THRESHOLD)].copy()

    # Create comparison label
    df['Comparison'] = df['group1'] + ' vs ' + df['group2']

    # Group by measurement
    for measurement, group_df in df.groupby('Outcome'):
        group_df = group_df.sort_values('Comparison').reset_index(drop=True)
        y_positions = range(len(group_df))

        # Determine color by effect size
        colors = group_df['Cohen_d'].apply(lambda x: LARGE_EFFECT_COLOUR if np.abs(x) > LARGE_EFFECT_THRESHOLD else SMALL_EFFECT_COLOUR)

        # Clip long error bars
        xerr_var = [
            (group_df['Cohen_d'] - group_df['lower']).abs(),
            (group_df['upper'] - group_df['Cohen_d']).abs()
        ]
        max_err = np.percentile(np.concatenate(xerr_var), 90)
        xerr_var = np.clip(xerr_var, 0, max_err)

        # Start plot
        plt.figure(figsize=(8, 0.6 * len(group_df)))
        ax = plt.gca()

        # Confidence intervals
        ax.errorbar(group_df['Cohen_d'], y_positions, xerr=xerr_var, fmt='o',
                    color='black', ecolor='lightgray', capsize=4, zorder=1)

        # Zero line
        ax.axvline(0, color='red', linestyle='--', linewidth=1)

        # Points
        ax.scatter(group_df['Cohen_d'], y_positions, c=colors, s=50, zorder=2)

        # Labels
        ax.set_yticks(y_positions)
        ax.set_yticklabels(group_df['Comparison'])
        ax.set_xlabel("Cohen's d")
        ax.set_title(f"Effect Sizes: {measurement}")

        # Significance annotations
        for i, (x, pval, pval_fdr) in enumerate(zip(group_df['Cohen_d'], group_df['p-adj'], group_df['p-adj-FDR'])):
            sig = ''
            if pval < P_ADJ_THRESHOLD:
                sig = '*'
            elif pval < P_ADJ_FDR_THRESHOLD:
                sig = '•'
            ax.text(x, i + P_MARKER_OFFSET, sig, fontsize=10, ha='center')
            ax.text(x, i - P_VAL_STR_OFFSET, f"p={pval:.3f}", fontsize=8, ha='center') # use pval or pval_fdr as needed

        # Legend
        legend_elements = [
            Line2D([0], [0], marker='o', color='w', label=f'|d| > {LARGE_EFFECT_THRESHOLD}', markerfacecolor=LARGE_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='o', color='w', label=f'|d| ≤ {LARGE_EFFECT_THRESHOLD}', markerfacecolor=SMALL_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='', color='w', label=f'* p < {P_ADJ_THRESHOLD} (uncorrected)')
            # ,Line2D([0], [0], marker='', color='w', label=f'• FDR < {P_ADJ_FDR_THRESHOLD}')
        ]
        ax.legend(handles=legend_elements, loc='lower right')

        # Symmetric x-limits
        max_val = np.ceil(np.abs(group_df['Cohen_d']).max() * 1.1)
        ax.set_xlim(-max_val, max_val)

        if not restricted:
            plt.tight_layout()

        # Save
        fname_prefix = 'forest_restricted' if restricted else 'forest_full'
        outfile = os.path.join(output_dir, f"{fname_prefix}_{measurement.replace(' ', '_')}.{fmt}")
        print(f"Saving: {outfile}")
        plt.savefig(outfile, dpi=dpi)
        if show:
            plt.show()
        plt.close()


def forest_plot(posthoc, output_dir, fmt='png', dpi=300, show=False, restricted=True):
    df = posthoc.copy()

    # Split group strings into sex and condition
    df[['group1_sex', 'group1_condition']] = df['group1'].str.split('_', expand=True)
    df[['group2_sex', 'group2_condition']] = df['group2'].str.split('_', expand=True)

    # Filter comparisons of interest
    df = df[((df['group1_sex'] == 'M') & (df['group2_sex'] == 'F')) |
            ((df['group1_condition'] == 'HF') & (df['group2_condition'] == 'C'))].copy()

    # Apply restricted filter if needed
    if restricted:
        df = df[(df['p-adj'] < 0.05) | (df['p-adj-FDR'] < 0.15)].copy()

    # Drop rows with any NaN or Inf in critical columns
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=['Cohen_d', 'lower', 'upper'])

    # Sort outcomes for consistent display
    df = df.sort_values('Outcome')
    df.reset_index(drop=True, inplace=True)
    df['Comparison'] = df['Outcome'] + ' (' + df['group1'] + ' vs ' + df['group2'] + ')' 
    y_positions = range(len(df))

    # Determine point color by effect size
    colors = df['Cohen_d'].apply(lambda x: LARGE_EFFECT_COLOUR if np.abs(x) > 0.5 else SMALL_EFFECT_COLOUR)

    # Clip long error bars
    xerr_var = [
        (df['Cohen_d'] - df['lower']).abs(),
        (df['upper'] - df['Cohen_d']).abs()
    ]
    max_err = np.percentile(np.concatenate(xerr_var), 90)
    xerr_var = np.clip(xerr_var, 0, max_err)

    # Plot
    plt.figure(figsize=(7, 0.6 * len(df)))
    ax = plt.gca()

    # Confidence intervals
    ax.errorbar(df['Cohen_d'], y_positions, xerr=xerr_var, fmt='o', color='black',
                ecolor='lightgray', capsize=4, zorder=1)

    # Vertical line for no effect
    ax.axvline(0, color='red', linestyle='--', linewidth=1)

    # Overlay points with color coding
    ax.scatter(df['Cohen_d'], y_positions, c=colors, s=50, zorder=2)

    # Axis labels
    ax.set_yticks(y_positions)
    ax.set_yticklabels(df['Comparison'])
    ax.set_xlabel("Cohen's d")
    ax.set_title("Effect sizes (Cohen's d)")

    # Annotate p-values and significance
    for i, (x, pval, pval_fdr) in enumerate(zip(df['Cohen_d'], df['p-adj'], df['p-adj-FDR'])):
        sig = ''
        if pval < P_ADJ_THRESHOLD:
            sig = '*'
        elif pval < P_ADJ_FDR_THRESHOLD:
            sig = '•'
        ax.text(x, i + P_MARKER_OFFSET, sig, fontsize=10, ha='center')
        ax.text(x, i -  P_VAL_STR_OFFSET, f"p={pval:.3f}", fontsize=8, ha='center')

    # Legend
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', label=f'|d| > {LARGE_EFFECT_THRESHOLD}', markerfacecolor=LARGE_EFFECT_COLOUR, markersize=MARKER_SIZE),
        Line2D([0], [0], marker='o', color='w', label=f'|d| ≤ {LARGE_EFFECT_THRESHOLD}', markerfacecolor=SMALL_EFFECT_COLOUR, markersize=MARKER_SIZE),
        Line2D([0], [0], marker='', color='w', label=f'* p < {P_ADJ_THRESHOLD} (uncorrected)')
        # ,Line2D([0], [0], marker='', color='w', label=f'• FDR < {P_ADJ_FDR_THRESHOLD}')
    ]
    ax.legend(handles=legend_elements, loc='lower right')

    # Symmetric x-limits
    max_val = np.ceil(np.abs(df['Cohen_d']).max() * 1.1)
    ax.set_xlim(-max_val, max_val)

    # Tight layout
    plt.tight_layout()

    # Save plot
    fname_prefix = 'forest_restricted' if restricted else 'forest_full'
    outfile = os.path.join(output_dir, f'{fname_prefix}_cohensd.{fmt}')
    print(f'Saving forest plot to {outfile}')
    plt.savefig(outfile, dpi=dpi)
    if show:
        plt.show()
    plt.close()



def mesh_activation_plots(report_df, mesh_csv, output_dir, fmt, dpi, show):

    df = pd.read_csv(mesh_csv)
    for idx, row in df.iterrows():
        mesh_col = row['Mesh']
        activation_col = row['Activation']
        plt.figure()
        sns.regplot(data=report_df, x=mesh_col, y=activation_col)
        plt.title(f"{mesh_col} vs {activation_col} (r={row['R']:.2f})")
        outfile = os.path.join(output_dir, f'scatter_{mesh_col}.{fmt}')
        print(f'Saving mesh activation plot to {outfile}')
        plt.savefig(outfile, dpi=dpi)
        if show: plt.show()
        plt.close()


def correlation_heatmap(corr_csv, output_dir, fmt='png', dpi=300, show=False):
    # Load the correlation data
    corr = pd.read_csv(corr_csv, index_col=0)

    # Create the heatmap plot
    plt.figure(figsize=(10, 8))  # Adjust figure size for better readability
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='vlag', center=0, 
                cbar_kws={'label': 'Correlation Coefficient'},
                annot_kws={'size': 10, 'weight': 'bold'},  # Adjust annotation size
                linewidths=0.5, linecolor='gray')  # Optional: adds lines between cells

    # Rotate axis labels for better visibility
    plt.xticks(rotation=45, ha='right', fontsize=12)
    plt.yticks(rotation=0, ha='right', fontsize=12)

    # Title
    plt.title('Correlation Matrix', fontsize=14, weight='bold')

    # Save the plot
    outfile = os.path.join(output_dir, f'heatmap_correlation.{fmt}')
    print(f'Saving correlation heatmap plot to {outfile}')
    plt.tight_layout()  # Ensure everything fits nicely
    plt.savefig(outfile, dpi=dpi)
    
    # Optionally show the plot
    if show:
        plt.show()
    
    plt.close()

def main():
    args = get_parser().parse_args()
    posthoc = pd.read_csv(args.posthoc_csv)

    df = load_data(args.input_file)
    outdir = args.output_dir or os.path.dirname(os.path.abspath(args.input_file))
    os.makedirs(outdir, exist_ok=True)

    default_metrics = METRICS_DICT['original'] 
    if args.derived_csv:
        derived_df = load_data(args.derived_csv)
        merge_keys = ['Case'] #  ['ID', 'Sex', 'Condition', 'HF_type']  # Adjust as needed
        df = pd.merge(df, derived_df, on=merge_keys, how='left')
        default_metrics += METRICS_DICT['derived']
    else :
        print('No derived metrics CSV provided. Only original metrics will be plotted:', default_metrics)

    metrics = args.metrics.split(',') if args.metrics else default_metrics
    if not all(m in df.columns for m in metrics):
        raise ValueError(f"Some metrics are not present in the data: {metrics}")

    forest_plot(posthoc, outdir, args.format, args.dpi, args.show)
    forest_plot_by_measurement(posthoc, outdir, args.format, args.dpi, args.show)
    mesh_activation_plots(df, args.mesh_corr_csv, outdir, args.format, args.dpi, args.show)
    correlation_heatmap(args.corr_matrix_csv, outdir, args.format, args.dpi, args.show)

if __name__ == '__main__':
    main()
