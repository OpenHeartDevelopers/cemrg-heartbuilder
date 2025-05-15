# plot_cardiac_distributions.py
"""
Script: plot_cardiac_distributions.py
Generates faceted box + swarm plots with HF_type overlay for key and derived metrics.
"""
import argparse
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from pandas.api.types import CategoricalDtype

METRICS_DICT = {
    'original' : ['TAT_LA', 'TAT_RA', 'TAT_A', 'TAT_LV', 'TAT_RV', 'TAT_V', 'Vol_LV', 'Vol_RV', 'delta_Vol_LV', 'delta_Vol_RV', 'delta_Vol_LA', 'delta_Vol_RA'],
    'derived'  : ['norm_delta_Vol_LV', 'norm_delta_Vol_RV'] 
}

# METRICS_DICT = {
#     'original' : ['TAT_LA', 'TAT_RA', 'TAT_A', 'TAT_LV', 'TAT_RV', 'TAT_V', 'Vol_LV', 'Vol_RV', 'delta_Vol_LV', 'delta_Vol_RV'],
#     'derived'  : ['Vol_LV_RV_Ratio', 'Vol_LA_RA_Ratio', 'norm_delta_Vol_LV', 'norm_delta_Vol_RV'] 
# }

hf_map = {
    'C': 'Control',
    'W': 'HF-Wide QRS',
    'N': 'HF-Narrow QRS'
}

tick_label_map = {
    'F_All': 'Female (All)',
    'M_All': 'Male (All)',
    'F_C': 'Female Control',
    'M_C': 'Male Control',
    'F_HF': 'Female HF',
    'M_HF': 'Male HF'
}

metric_tick_map = {
    'TAT_A': 'Atrial TAT',
    'TAT_LA': 'Left Atrium TAT',
    'TAT_RA': 'Right Atrium TAT',
    'TAT_LV': 'Left Ventricle TAT',
    'TAT_RV': 'Right Ventricle TAT',
    'TAT_V': 'Ventricular TAT',
    'Vol_LV': 'LV Volume',
    'Vol_RV': 'RV Volume',
    'delta_Vol_LV': 'LV Volume Change',
    'delta_Vol_RV': 'RV Volume Change',
    'Vol_LV_RV_Ratio': 'LV/RV Volume Ratio',
    'Vol_LA_RA_Ratio': 'LA/RA Volume Ratio',
    'norm_delta_Vol_LV': 'Normalized LV Volume Change',
    'norm_delta_Vol_RV': 'Normalized RV Volume Change'
}

def get_parser():
    parser = argparse.ArgumentParser(
        description='Plot distributions of cardiac metrics (Sex × Condition with HF_type overlay)'
    )
    parser.add_argument('--input-file', '-input-file', help='Input CSV file with raw and derived metrics')
    parser.add_argument('--derived-csv', '-derived_csv', default=None)
    parser.add_argument('--metrics', default=None, help='Comma-separated list of metrics to plot (default set in script)')
    parser.add_argument('--output_dir', default=None, help='Directory to save figures (default: same as CSV)')
    parser.add_argument('--palette', default='Set2', choices=['Set2', 'Paired', 'pastel', 'deep', 'colorblind'], help='Seaborn palette to use')
    parser.add_argument('--format', default='png', choices=['png','pdf','svg'], help='File format for saving figures')
    parser.add_argument('--dpi', type=int, default=300, help='DPI for saved figures')
    parser.add_argument('--show', action='store_true', help='Display plots interactively')

    return parser


def load_data(path):
    df = pd.read_csv(path)
    return df

def plot_flat_distribution(df, metrics, output_dir, palette, fmt, dpi, show):
    """
    Plots a single flat distribution (no faceting) with Sex_HFtype groups on x-axis,
    swarm color-coded by Condition.
    """
    df = df.copy().reset_index(drop=True)

    # Clean/rename HF_type and Condition values

    df['HF_type'] = df['HF_type'].map(hf_map).fillna('Undefined')
    df['Sex_Condition'] = df['Sex'] + '_' + df['Condition']

    # Create aggregate rows for Female_All and Male_All
    df_all_f = df[df['Sex'] == 'F'].copy()
    df_all_f['Sex_Condition'] = 'F_All'
    df_all_m = df[df['Sex'] == 'M'].copy()
    df_all_m['Sex_Condition'] = 'M_All'

    # Concatenate to the main dataframe
    df = pd.concat([df_all_f, df_all_m, df], ignore_index=True)

    # Create the desired order
    # desired_order = ['F_C', 'M_C', 'F_HF', 'M_HF']
    # df['Sex_Condition'] = pd.Categorical(df['Sex_Condition'], categories=order, ordered=True)

    desired_order = ['F_All', 'M_All', 'F_C', 'M_C', 'F_HF', 'M_HF']
    cat_type = CategoricalDtype(categories=desired_order, ordered=True)
    df['Sex_Condition'] = df['Sex_Condition'].astype(cat_type)
    
    # Set correct ticks (removes warnings)
    n = len(desired_order)
    
    sns.set_style("whitegrid")
    for metric in metrics:
        plt.figure(figsize=(12, 6))
        ax = sns.boxplot(
            data=df,
            x='Sex_Condition',
            y=metric,
            color='lightgray',  # neutral box color
            fliersize=0  # hide outlier dots to avoid double-plotting
        )
        sns.swarmplot(
            data=df,
            x='Sex_Condition',
            y=metric,
            hue='HF_type',
            dodge=True,
            ax=ax,
            palette=palette,
            size=4
        )

        tick_metric = metric_tick_map.get(metric, metric)
        ax.set_title(f'Distribution of {tick_metric} by Sex and Condition', fontsize=14)
        ax.set_xlabel('Sex and Condition', fontsize=12)
        ax.set_ylabel(tick_metric, fontsize=12)
        # ax.set_xticklabels(ax.get_xticklabels())
        ax.set_xticks(range(n)) # removes watning
        ax.set_xticklabels([tick_label_map.get(label.get_text(), label.get_text()) 
                    for label in ax.get_xticklabels()], rotation=0)

        plt.legend(title='Condition', bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()

        outfile = os.path.join(output_dir, f'flat_dist_{metric}.{fmt}')
        print(f"Saving figure to {outfile}")
        plt.savefig(outfile, dpi=dpi)
        if show:
            plt.show()
        plt.close()


def plot_distributions(df, metrics, output_dir, palette, fmt, dpi, show):
    # Prepare data for faceting
    df = df.copy().reset_index(drop=True)
    df['Sex_Cond'] = df['Sex'] + '_' + df['Condition']
    
    # HFfacet: overall and by HF_type
    df_all = df.copy(); df_all['HFfacet'] = 'ALL'
    df['HFfacet'] = df['HF_type'].fillna('Undefined')
    df_plot = pd.concat([df_all, df], ignore_index=True)

    sns.set_palette(palette)
    for metric in metrics:
        # Faceted boxplot
        g = sns.catplot(
            data=df_plot,
            x='Sex_Cond', y=metric,
            row='HFfacet', col=None,
            kind='box',
            height=4, aspect=1.5,
            sharey=False
        )

        ##
        g.add_legend()
        g._legend.set_bbox_to_anchor((1, 0.5))  # Puts it to the right side, vertically centered 

        # Overlay swarmplot on each facet
        for ax in g.axes.flatten():
            facet_val = ax.get_title().split(' = ')[1]
            sub = df_plot[df_plot['HFfacet'] == facet_val]
            sns.swarmplot(
                data=sub,
                x='Sex_Cond', y=metric,
                hue='HF_type', dodge=True,
                ax=ax, palette='deep', legend=False
            )
            ax.set_xticklabels(ax.get_xticklabels(), rotation=45)

        tick_metric = metric_tick_map.get(metric, metric)
        g.figure.subplots_adjust(top=0.9)
        g.figure.suptitle(f'Distribution of {tick_metric} by Sex_Condition & HF_type', y=1.02)

        outfile = os.path.join(output_dir, f'dist_{metric}.{fmt}')
        g.savefig(outfile, dpi=dpi)
        if show:
            plt.show()
        plt.close()

def main():
    args = get_parser().parse_args()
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

    # plot_distributions(df, metrics, outdir, args.palette, args.format, args.dpi, args.show)
    plot_flat_distribution(df, metrics, outdir, args.palette, args.format, args.dpi, args.show)

if __name__ == '__main__':
    main()
