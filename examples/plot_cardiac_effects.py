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
from scipy.stats import norm

from plot_cardiac_distributions import METRICS_DICT, metric_tick_map, tick_label_map

LARGEST_EFFECT_COLOUR = 'red'
LARGE_EFFECT_COLOUR = 'green'
LARGE_EFFECT_THRESHOLD = 0.8
SMALL_EFFECT_COLOUR = 'gray'
MARKER_SIZE = 6
P_ADJ_THRESHOLD = 0.05
P_ADJ_FDR_THRESHOLD = 0.050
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

def forest_plot( posthoc,  output_dir,  fmt='png',  dpi=300,  show=False,  restricted=False,  group_by_measurement=False):
    df = posthoc.copy()

    # Split groups into sex and condition
    df[['group1_sex', 'group1_condition']] = df['group1'].str.split('_', expand=True)
    df[['group2_sex', 'group2_condition']] = df['group2'].str.split('_', expand=True)

    # Keep only M vs F or HF vs C
    df = df[((df['group1_sex'] == 'M') & (df['group2_sex'] == 'F')) |
            ((df['group1_condition'] == 'HF') & (df['group2_condition'] == 'C'))].copy()

    # Drop NaNs/Infs
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=['Cohen_d', 'lower', 'upper'])

    # Filter for significant if restricted
    if restricted:
        df = df[(df['p-adj'] < P_ADJ_THRESHOLD) | (df['p-adj-FDR'] < P_ADJ_FDR_THRESHOLD)].copy()

    # Choose label and grouping
    if group_by_measurement:
        df['Comparison'] = df['group1'] + ' vs ' + df['group2']
        groups = df.groupby('Outcome')
    else:
        # Apply pretty label per row
        df['Comparison'] = df.apply(
            lambda row: f"{metric_tick_map.get(row['Outcome'], row['Outcome'])} ({row['group1']} vs {row['group2']})",
            axis=1
        )
        groups = [('All Outcomes', df.sort_values('Outcome'))]

    # Plot one forest plot per group (or all together)
    for label, group_df in groups:
        group_df = group_df.reset_index(drop=True)
        y_positions = range(len(group_df))

        # Colors and error bars
        def get_effect_colour(x):
            if np.abs(x) > 1.2:
                return LARGEST_EFFECT_COLOUR
            elif np.abs(x) > LARGE_EFFECT_THRESHOLD:
                return LARGE_EFFECT_COLOUR
            else:
                return SMALL_EFFECT_COLOUR

        colors = group_df['Cohen_d'].apply(get_effect_colour)
        xerr_var = [
            (group_df['Cohen_d'] - group_df['lower']).abs(),
            (group_df['upper'] - group_df['Cohen_d']).abs()
        ]
        max_err = np.percentile(np.concatenate(xerr_var), 90)
        xerr_var = np.clip(xerr_var, 0, max_err)

        # Start plotting
        plt.figure(figsize=(8, 0.6 * len(group_df)))
        ax = plt.gca()
        ax.errorbar(group_df['Cohen_d'], y_positions, xerr=xerr_var, fmt='o',
                    color='black', ecolor='lightgray', capsize=4, zorder=1)
        ax.axvline(0, color='red', linestyle='--', linewidth=1)
        ax.scatter(group_df['Cohen_d'], y_positions, c=colors, s=50, zorder=2)
        ax.set_yticks(y_positions)
        ax.set_yticklabels(group_df['Comparison'])
        ax.set_xlabel("Cohen's d")

        pretty_label = metric_tick_map.get(label, label)
        title = f"Effect Sizes: {pretty_label}" if group_by_measurement else "Effect sizes (Cohen's d)"
        ax.set_title(title)

        for i, (x, pval, pval_fdr) in enumerate(zip(group_df['Cohen_d'], group_df['p-adj'], group_df['p-adj-FDR'])):
            sig = ''
            if pval_fdr < P_ADJ_FDR_THRESHOLD:
                sig = '•'
            elif pval < P_ADJ_THRESHOLD:
                sig = '*'    
                
            ax.text(x, i + P_MARKER_OFFSET, sig, fontsize=10, ha='center')
            ax.text(x, i - P_VAL_STR_OFFSET, f"p={pval:.3f}", fontsize=8, ha='center')

        legend_elements = [
            Line2D([0], [0], marker='o', color='w', label=f'|d| > {LARGE_EFFECT_THRESHOLD}', 
                   markerfacecolor=LARGE_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='o', color='w', label=f'|d| ≤ {LARGE_EFFECT_THRESHOLD}', 
                   markerfacecolor=SMALL_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='', color='w', label=f'* p < {P_ADJ_THRESHOLD} (uncorrected)'), 
            Line2D([0], [0], marker='', color='w', label=f'• p < {P_ADJ_FDR_THRESHOLD} (FDR corrected)')
        ]
        ax.legend(handles=legend_elements, loc='lower right')

        max_val = np.ceil(np.abs(group_df['Cohen_d']).max() * 10.05)
        ax.set_xlim(-max_val, max_val)

        # Adjust layout to prevent y-tick label clipping
        plt.subplots_adjust(left=0.35)  # Increase if labels still get cut

        # Save
        fname_prefix = 'forest_restricted' if restricted else 'forest_full'
        fname_suffix = label.replace(' ', '_') if group_by_measurement else 'cohensd'
        outfile = os.path.join(output_dir, f"{fname_prefix}_{fname_suffix}.{fmt}")
        print(f"Saving: {outfile}")
        plt.savefig(outfile, dpi=dpi)
        if show:
            plt.show()
        plt.close()


def forest_plot_by_measurement(posthoc, output_dir, fmt='png', dpi=300, show=False, restricted=False):
    forest_plot(posthoc, output_dir, fmt, dpi, show, restricted=restricted, group_by_measurement=True)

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

def forest_plot_from_csv(csv_path,
                         output_dir,
                         fmt='png',
                         dpi=300,
                         show=False,
                         restricted=False,
                         group_by_measurement=False):
    # 1) Load
    df = pd.read_csv(csv_path)

    # 2) Identify only the contrasts we want
    #    – Sex:     group1/group2 both in {M, F}
    #    – Condition: both in {HF, C}
    is_sex = df['group1'].isin(['M','F', 'M_HF', 'M_C', 'F_HF', 'F_C']) & df['group2'].isin(['M','F', 'M_HF', 'M_C', 'F_HF', 'F_C'])
    is_cond= df['group1'].isin(['HF','C', 'M_HF', 'M_C', 'F_HF', 'F_C']) & df['group2'].isin(['HF','C', 'M_HF', 'M_C', 'F_HF', 'F_C'])
    df = df[ is_sex | is_cond ].copy()

    # 3) Drop any NaN or Inf in d
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=['Cohen_d'])

    # 5) Filter significant if requested
    if restricted:
        df = df[(df['p-raw'] < P_ADJ_THRESHOLD) | (df['p-adj'] < P_ADJ_FDR_THRESHOLD)]

    # 6) Build the labels & grouping
    if group_by_measurement:
        df['Comparison'] = df['group1'] + ' vs ' + df['group2']
        groups = df.groupby('Outcome')
    else:
        df['Comparison'] = df['Outcome'] + ': ' + df['group1'] + ' vs ' + df['group2']
        groups = [('All Outcomes', df.sort_values('Outcome'))]

    # 7) Plot each panel
    for label, grp in groups:
        grp = grp.reset_index(drop=True)
        ys  = np.arange(len(grp))

        # classify effect‐size colouring
        colors = grp['Cohen_d'].abs().apply(
            lambda d: LARGE_EFFECT_COLOUR if np.abs(d) > LARGE_EFFECT_THRESHOLD else SMALL_EFFECT_COLOUR
        )

        # compute symmetric error bars
        err = [
            (grp['Cohen_d'] - grp['lower']).abs(), 
            (grp['upper'] - grp['Cohen_d']).abs()
        ]

        max_err = np.percentile(np.concatenate(err), 90)
        err = np.clip(err, 0, max_err)

        plt.figure(figsize=(8, 0.6 * len(grp)))
        ax = plt.gca()
        
        ax.errorbar(grp['Cohen_d'], ys, xerr=err, fmt='o', color='black', ecolor='lightgray', capsize=4, zorder=1)
        ax.axvline(0, color='red', linestyle='--')
        ax.scatter(grp['Cohen_d'], ys, c=colors, s=50, zorder=2)

        ax.set_yticks(ys)
        ax.set_yticklabels(grp['Comparison'], fontsize=9)
        ax.set_xlabel("Cohen's d")
        ax.set_title(f"Effect sizes ({label})" if group_by_measurement 
                     else "Effect sizes (Cohen's d)")

        # annotate p‐values & significance markers
        for i, (x, pval, pval_fdr) in enumerate(zip(grp['Cohen_d'], grp['p-raw'], grp['p-adj'])):
            sig = ''
            if pval_fdr < P_ADJ_FDR_THRESHOLD:
                sig = '•'
            elif pval < P_ADJ_THRESHOLD:
                sig = '*'    
                
            ax.text(x, i + P_MARKER_OFFSET, sig, fontsize=10, ha='center')
            ax.text(x, i - P_VAL_STR_OFFSET, f"p={pval:.3f}", fontsize=8, ha='center')

        # legend
        legend_elements = [
            Line2D([0], [0], marker='o', color='w', label=f'|d| > {LARGE_EFFECT_THRESHOLD}', 
                   markerfacecolor=LARGE_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='o', color='w', label=f'|d| ≤ {LARGE_EFFECT_THRESHOLD}', 
                   markerfacecolor=SMALL_EFFECT_COLOUR, markersize=MARKER_SIZE),
            Line2D([0], [0], marker='', color='w', label=f'* p < {P_ADJ_THRESHOLD} (uncorrected)'), 
            Line2D([0], [0], marker='', color='w', label=f'• p < {P_ADJ_FDR_THRESHOLD} (FDR corrected)')
        ]
        ax.legend(handles=legend_elements, loc='lower right')

        # tighten & save
        maxd = np.ceil(grp['Cohen_d'].abs().max()*1.05)
        ax.set_xlim(-maxd, maxd)
        plt.subplots_adjust(left=0.35)

        out_fn = f"CLASSIC_{'restricted_' if restricted else ''}forest_{label.replace(' ','_')}.{fmt}"
        out_path = os.path.join(output_dir, out_fn)
        print("Saving", out_path)
        plt.savefig(out_path, dpi=dpi)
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
    forest_plot(posthoc, outdir, args.format, args.dpi, args.show, restricted=True)
    forest_plot_by_measurement(posthoc, outdir, args.format, args.dpi, args.show)

    csv_path = os.path.join(outdir, 'classic_posthoc_results.csv')
    if os.path.exists(csv_path):
        forest_plot_from_csv(csv_path, outdir, args.format, args.dpi, args.show, restricted=False)
        forest_plot_from_csv(csv_path, outdir, args.format, args.dpi, args.show, restricted=True)

    mesh_activation_plots(df, args.mesh_corr_csv, outdir, args.format, args.dpi, args.show)
    correlation_heatmap(args.corr_matrix_csv, outdir, args.format, args.dpi, args.show)

if __name__ == '__main__':
    main()
