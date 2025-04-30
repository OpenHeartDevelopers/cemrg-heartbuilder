import argparse
import os

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

def load_data(csv_file, remove_excluded=False):
    df = pd.read_csv(csv_file)
    
    if remove_excluded:
        df = df[df['Exclude_for_now'] != 1]

    if 'Unnamed: 1' in df.columns:
        df = df.drop(columns=['Unnamed: 1'])
    for col in ['Sex', 'Condition', 'HF_type']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.upper()
    return df

def plot_boxplot_sex(df, output_dir):
    plt.figure()
    sns.boxplot(data=df, x='Sex', y='MAX_STRAINS_LV')
    plt.title('MAX_STRAINS_LV by Sex')
    plt.savefig(os.path.join(output_dir, 'boxplot_max_strains_lv_sex.png'))
    plt.close()

def plot_boxplot_condition(df, output_dir):
    plt.figure()
    sns.boxplot(data=df, x='Condition', y='MAX_STRAINS_V')
    plt.title('MAX_STRAINS_V by Condition')
    plt.savefig(os.path.join(output_dir, 'boxplot_max_strains_v_condition.png'))
    plt.close()

def plot_violin_hf_subtype(df, output_dir):
    hf_df = df[df['Condition'] == 'HF']
    plt.figure()
    sns.violinplot(data=hf_df, x='HF_type', y='Vol_LV')
    plt.title('Vol_LV by HF Subtype (W/N)')
    plt.savefig(os.path.join(output_dir, 'violin_vol_lv_hf_type.png'))
    plt.close()

def plot_stripplot_sex_condition(df, output_dir):
    plt.figure()
    sns.stripplot(data=df, x='Sex', y='STRAINS_LV', hue='Condition', jitter=True, dodge=True)
    plt.title('STRAINS_LV by Sex and Condition')
    plt.legend(title='Condition')
    plt.savefig(os.path.join(output_dir, 'stripplot_strains_lv_sex_condition.png'))
    plt.close()

def plot_pairplot_max_strains(df, output_dir):
    sns.pairplot(df, vars=[
        'MAX_STRAINS_LV', 'MAX_STRAINS_RV', 'MAX_STRAINS_LA',
        'MAX_STRAINS_RA', 'MAX_STRAINS_V', 'MAX_STRAINS_A'
    ], hue='Sex')
    plt.suptitle('Pairplot of MAX_STRAINS metrics by Sex', y=1.02)
    plt.savefig(os.path.join(output_dir, 'pairplot_max_strains_sex.png'))
    plt.close()

def get_parser() : 
    parser = argparse.ArgumentParser(description='Generate plots from cardiac data CSV.')
    parser.add_argument('--input-file', type=str, help='Path to the input CSV file.')
    parser.add_argument('--remove-excluded', action='store_true', help='Remove excluded samples from the analysis.')
    return parser

def main():
    parser = get_parser()
    args = parser.parse_args()

    df = load_data(args.input_file, remove_excluded=args.remove_excluded)
    output_dir = os.path.dirname(os.path.abspath(args.input_file))

    plot_boxplot_sex(df, output_dir)
    plot_boxplot_condition(df, output_dir)
    plot_violin_hf_subtype(df, output_dir)
    plot_stripplot_sex_condition(df, output_dir)
    plot_pairplot_max_strains(df, output_dir)

    print(f"Plots saved in {output_dir}")

if __name__ == '__main__':
    main()
