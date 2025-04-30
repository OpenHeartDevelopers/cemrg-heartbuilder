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


def get_parser():
    parser = argparse.ArgumentParser(
        description='Plot distributions of cardiac metrics (Sex × Condition with HF_type overlay)'
    )
    parser.add_argument('csv_file', help='Input CSV file with raw and derived metrics')
    parser.add_argument('--metrics', default=None,
                        help='Comma-separated list of metrics to plot (default set in script)')
    parser.add_argument('--output_dir', default=None,
                        help='Directory to save figures (default: same as CSV)')
    parser.add_argument('--palette', default='pastel',
                        help='Seaborn palette to use')
    parser.add_argument('--format', default='png', choices=['png','pdf','svg'],
                        help='File format for saving figures')
    parser.add_argument('--dpi', type=int, default=300, help='DPI for saved figures')
    parser.add_argument('--show', action='store_true', help='Display plots interactively')
    return parser


def load_data(path):
    df = pd.read_csv(path)
    return df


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
        g.figure.subplots_adjust(top=0.9)
        g.figure.suptitle(f'Distribution of {metric} by Sex_Condition & HF_type', y=1.02)

        outfile = os.path.join(output_dir, f'dist_{metric}.{fmt}')
        g.savefig(outfile, dpi=dpi)
        if show:
            plt.show()
        plt.close()


def main():
    args = get_parser().parse_args()
    df = load_data(args.csv_file)
    outdir = args.output_dir or os.path.dirname(os.path.abspath(args.csv_file))
    os.makedirs(outdir, exist_ok=True)

    default_metrics = [
        'Vol_LV', 'Vol_RV', 'STRAINS_LV', 'STRAINS_V',
        'Atr_to_Vent_Strain_Ratio', 'Vol_LV_RV_Ratio', 'Sym_Vol_LV_RV'
    ]
    metrics = args.metrics.split(',') if args.metrics else default_metrics

    plot_distributions(df, metrics, outdir, args.palette, args.format, args.dpi, args.show)

if __name__ == '__main__':
    main()
