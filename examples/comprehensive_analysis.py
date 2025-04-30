import argparse
import os
import pandas as pd
import numpy as np
from scipy.stats import shapiro, pearsonr, spearmanr, ttest_ind, mannwhitneyu, levene
import statsmodels.formula.api as smf
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

derived_report_file='derived_report.csv'
summary_table_file='summary_table.csv'
anova_results_file='anova_results.csv'
posthoc_results_file='posthoc_results.csv'
mesh_activation_correlations_file='mesh_activation_correlations.csv'

def load_and_clean(csv_file, remove_excluded=False):
    df = pd.read_csv(csv_file)
    
    if remove_excluded:
        df = df[df['Exclude_for_now'] != 1]

    if 'Unnamed: 1' in df.columns:
        df = df.drop(columns=['Unnamed: 1'])
    for col in ['Sex', 'Condition', 'HF_type']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.upper()
    return df

def derive_metrics(df):
    # Strain per volume
    for chamber in ['LV','RV','LA','RA']:
        df[f'STRAIN_per_VOL_{chamber}'] = df[f'STRAINS_{chamber}'] / df[f'Vol_{chamber}']
    # Atrial-to-Ventricular strain ratio (mean atrial strains / mean ventricular strains)
    df['Atr_to_Vent_Strain_Ratio'] = (
        df[['STRAINS_LA','STRAINS_RA']].mean(axis=1) /
        df[['STRAINS_LV','STRAINS_RV']].mean(axis=1)
    )
    # Left-to-Right volume ratios
    df['Vol_LV_RV_Ratio'] = df['Vol_LV'] / df['Vol_RV']
    df['Vol_LA_RA_Ratio'] = df['Vol_LA'] / df['Vol_RA']
    # Symmetry metrics
    df['Sym_Vol_LV_RV'] = (df['Vol_LV'] - df['Vol_RV']).abs()
    df['Sym_Vol_LA_RA'] = (df['Vol_LA'] - df['Vol_RA']).abs()
    derived_cols = [c for c in df.columns if any(prefix in c for prefix in [
        'STRAIN_per_VOL','Atr_to_Vent','Vol_LV_RV_Ratio','Vol_LA_RA_Ratio','Sym_Vol'
    ])]
    return df, df.set_index('Case')[derived_cols]

def summary_table(df, derived_df):
    # Define groups
    groups = {
        'All_M': (df['Sex']=='M'),
        'All_F': (df['Sex']=='F'),
        'HF_M': ((df['Condition']=='HF') & (df['Sex']=='M')),
        'HF_F': ((df['Condition']=='HF') & (df['Sex']=='F')),
        'HF-W_M': ((df['Condition']=='HF') & (df['HF_type']=='W') & (df['Sex']=='M')),
        'HF-W_F': ((df['Condition']=='HF') & (df['HF_type']=='W') & (df['Sex']=='F')),
        'HF-N_M': ((df['Condition']=='HF') & (df['HF_type']=='N') & (df['Sex']=='M')),
        'HF-N_F': ((df['Condition']=='HF') & (df['HF_type']=='N') & (df['Sex']=='F'))
    }
    summary = []
    all_metrics = [col for col in df.columns if col.startswith(('Vol_','STRAINS_','MAX_STRAINS_','V_TAT','A_TAT'))] + list(derived_df.columns)
    for grp, mask in groups.items():
        sub = df[mask]
        for metric in all_metrics:
            if metric in sub.columns:
                mean = sub[metric].mean()
                sd = sub[metric].std()
                summary.append([grp, metric, mean, sd, sub.shape[0]])
    return pd.DataFrame(summary, columns=['Group','Metric','Mean','SD','N'])

def two_way_anova(df, outcome, adjust_age, adjust_weight):
    formula = f"{outcome} ~ C(Sex) * C(Condition)"
    if adjust_age:
        formula += " + Age"
    if adjust_weight:
        formula += " + Weight"
    model = smf.ols(formula, data=df).fit()
    aov = sm.stats.anova_lm(model, typ=2)
    # Eta squared
    aov['eta_sq'] = aov['sum_sq'] / aov['sum_sq'].sum()
    return aov.reset_index().rename(columns={'index':'Effect'})

def posthoc_tukey(df, outcome):
    # Create a combined group label
    df['Grp'] = df['Sex'] + '_' + df['Condition']
    mc = sm.stats.multicomp.pairwise_tukeyhsd(df[outcome], df['Grp'])
    return pd.DataFrame(data=mc._results_table.data[1:], columns=mc._results_table.data[0])

def effect_size_cohen_d(x, y):
    nx, ny = len(x), len(y)
    dof = nx + ny - 2
    pooled_sd = np.sqrt(((nx-1)*x.std()**2 + (ny-1)*y.std()**2) / dof)
    return (x.mean() - y.mean()) / pooled_sd


def run_analysis(args):
    df = load_and_clean(args.csv_file, args.remove_excluded)
    df, derived_df = derive_metrics(df)

    # Save derived metrics
    derived_df.to_csv(os.path.join(args.output_dir, derived_report_file))
    print(f'Saved to {derived_report_file}')

    # Summary table
    summary = summary_table(df, derived_df)
    summary.to_csv(os.path.join(args.output_dir, summary_table_file), index=False)
    print(f'Saved to {summary_table_file}')

    # Levene's test for Vol_LV by Sex and Condition
    lev_sex = levene(df[df['Sex']=='M']['Vol_LV'], df[df['Sex']=='F']['Vol_LV'], nan_policy='omit')
    lev_cond = levene(df[df['Condition']=='HF']['Vol_LV'], df[df['Condition']=='C']['Vol_LV'], nan_policy='omit')

    # ANOVA and post-hoc
    outcomes = ['Vol_LV','STRAINS_LV'] + list(derived_df.columns)
    all_aov = []
    all_post = []
    for outcome in outcomes:
        aov = two_way_anova(df, outcome, args.adjust_age, args.adjust_weight)
        aov['Outcome'] = outcome
        all_aov.append(aov)
        post = posthoc_tukey(df, outcome)
        post['Outcome'] = outcome
        post['Cohen_d'] = post.apply(lambda row: effect_size_cohen_d(
            df[df['Sex']+'_'+df['Condition']==row['group1']][outcome].dropna(),
            df[df['Sex']+'_'+df['Condition']==row['group2']][outcome].dropna()), axis=1)
        # FDR correction
        post['p-adj-FDR'] = multipletests(post['p-adj'], method='fdr_bh')[1] 
        all_post.append(post)

    # Save results
    
    pd.concat(all_aov).to_csv(os.path.join(args.output_dir, anova_results_file), index=False)
    print(f'Saved to {anova_results_file}')
    pd.concat(all_post).to_csv(os.path.join(args.output_dir, posthoc_results_file), index=False)
    print(f'Saved to {posthoc_results_file}')

    # Correlations (mesh size vs activation)
    corr = []
    for mesh, act in [('N_Ventricles','V_TAT'),('N_Atria','A_TAT')]:
        r, p = (pearsonr if shapiro(df[mesh].dropna())[1]>0.05 and shapiro(df[act].dropna())[1]>0.05 else spearmanr)(
            df[mesh].dropna(), df[act].dropna())
        corr.append([mesh, act, r, p])
    pd.DataFrame(corr, columns=['Mesh','Activation','R','P']).to_csv(
        os.path.join(args.output_dir, mesh_activation_correlations_file), index=False)
    print(f'Saved to {mesh_activation_correlations_file}')

    print(f"Analysis complete. Results in {args.output_dir}")

def get_parser():
    parser = argparse.ArgumentParser(description='Comprehensive cardiac data analysis')
    parser.add_argument('csv_file', help='Path to input CSV')
    parser.add_argument('--remove-excluded', action='store_true', help='Remove excluded samples from the analysis.')
    parser.add_argument('--adjust-age', action='store_true', help='Adjust analyses for Age')
    parser.add_argument('--adjust-weight', action='store_true', help='Adjust analyses for Weight')
    return parser

if __name__ == '__main__':
    parser = get_parser()
    args = parser.parse_args()
    args.output_dir = os.path.dirname(os.path.abspath(args.csv_file))
    run_analysis(args)
