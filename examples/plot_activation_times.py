# examples/plot_activation_times.py
import os 
import argparse 

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from cemrg_heartbuilder.common.config import configure_logging
logger = configure_logging(log_name=__name__)

X_CHOICES = ['condition', 'sex', 'qrs']
HUE_CHOICES = ['sex', 'condition', 'qrs']
PLOT_CHOICES = ['boxplot', 'violinplot', 'stripplot']
def parse_choice(choice:str, choices: list) :
    if choice not in choices : 
        raise ValueError(f'Invalid choice: {choice}. Choose from {choices}')
    if choice == 'qrs' : 
        choice = 'qrs_duration'
    choice_label_str = choice.replace('_', ' ').title()
    return choice, choice_label_str


def main(args) : 
    csv_file = args.input_file
    if not os.path.exists(csv_file):
        raise FileNotFoundError(f'File {csv_file} not found.')
    
    # Load the CSV file.
    df = pd.read_csv(csv_file)

    # Optionally, convert columns to numeric (if needed) and handle missing values.
    df['atria_activation_time'] = pd.to_numeric(df['atria_activation_time'], errors='coerce')
    df['ventricle_activation_time'] = pd.to_numeric(df['ventricle_activation_time'], errors='coerce')

    # For HF cases, we might want to extract the subcategory from the qrs_duration column.
    df['hf_subcategory'] = df.apply(lambda row: row['qrs_duration'] if row['condition'] == 'HF' else None, axis=1)

    fig, axes = plt.subplots(1, 2, figsize=(20, 6))

    x_choice, x_label_str = parse_choice(args.x, X_CHOICES)
    hue_choice, hue_label_str = parse_choice(args.hue, HUE_CHOICES)
    plot_choice = args.plot

    logger.info(f'Plotting activation times by {x_label_str} and {hue_label_str} using {plot_choice}...')
    logger.info(f'X-axis variable: {x_choice}')
    logger.info(f'Hue variable: {hue_choice}')

    if x_choice == hue_choice :
        raise ValueError(f'X-axis variable and hue variable cannot be the same: {x_choice}')

    plot_func = getattr(sns, plot_choice)

    # Create a plot for atria activation time by condition and sex.
    plot_func(ax=axes[0], x=x_choice, y='atria_activation_time', hue=hue_choice, data=df)
    axes[0].set_title(f'Atria Activation Time by {x_label_str} and {hue_label_str}')
    axes[0].set_xlabel(x_label_str)
    axes[0].set_ylabel('Atria Activation Time')

    # Create a plot for ventricle activation time by condition and sex.
    plot_func(ax=axes[1], x=x_choice, y='ventricle_activation_time', hue=hue_choice, data=df)
    axes[1].set_title(f'Ventricle Activation Time by {x_label_str} and {hue_label_str}')
    axes[1].set_xlabel(x_label_str)
    axes[1].set_ylabel('Ventricle Activation Time')

    plt.tight_layout()
    plt.show()

if __name__ == '__main__' : 
    parser = argparse.ArgumentParser(description='Plot activation times from a CSV file.')
    parser.add_argument('-in', '--input-file', type=str, help='Path to the input CSV file.')
    parser.add_argument('-x', '--x', type=str, choices=X_CHOICES, default='condition', help='X-axis variable.')
    parser.add_argument('-hue', '--hue', type=str, choices=HUE_CHOICES, default='sex', help='Hue variable.')
    parser.add_argument('-plot', '--plot', type=str, choices=PLOT_CHOICES, default='boxplot', help='Type of plot.')
    args = parser.parse_args()
    main(args)