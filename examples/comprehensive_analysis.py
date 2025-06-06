import argparse
import os
import pandas as pd
import numpy as np
from scipy.stats import shapiro, pearsonr, spearmanr, ttest_ind, mannwhitneyu, levene, norm 
import statsmodels.formula.api as smf
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.multicomp import pairwise_tukeyhsd

from plot_cardiac_distributions import METRICS_DICT

derived_report_file='derived_report.csv'
summary_table_file='summary_table.csv'
anova_results_file='anova_results.csv'
posthoc_results_file='posthoc_results.csv'
mesh_activation_correlations_file='mesh_activation_correlations.csv'
corr_matrix_file='correlation_matrix.csv'
levene_test_results_file='levene_test_results.csv'

classic_anova_results_file='classic_anova_results.csv'
classic_posthoc_results_file='classic_posthoc_results.csv'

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
# Case,Sex,Condition,HF_type,Age,Weight,N_Ventricles,N_Atria,TAT_V,TAT_A,Vol_LV,Vol_RV,Vol_LA,Vol_RA,delta_Vol_LV,delta_Vol_RV,delta_Vol_LA,delta_Vol_RA,STRAINS_LV,STRAINS_RV,ST, RAINS_LA,STRAINS_RA,STRAINS_V,STRAINS_A,MAX_STRAINS_LV,MAX_STRAINS_RV,MAX_STRAINS_LA,MAX_STRAINS_RA,MAX_STRAINS_V,MAX_STRAINS_A
def derive_metrics(df, strain_per_vol=False, atr_to_vent_ratio=False, vol_ratio=True, symmetry=False):
    list_of_derived = []  #[ 'STRAIN_per_VOL','Atr_to_Vent','Vol_LV_RV_Ratio','Vol_LA_RA_Ratio','Sym_Vol']
    # Strain per volume
    if strain_per_vol:
        for chamber in ['LV','RV','LA','RA']:
            df[f'STRAIN_per_VOL_{chamber}'] = df[f'STRAINS_{chamber}'] / df[f'Vol_{chamber}']
        list_of_derived.append('STRAINS_per_VOL')
    
    if atr_to_vent_ratio:
        # Atrial-to-Ventricular strain ratio (mean atrial strains / mean ventricular strains)
        df['Atr_to_Vent_Strain_Ratio'] = (
            df[['STRAINS_LA','STRAINS_RA']].mean(axis=1) /
            df[['STRAINS_LV','STRAINS_RV']].mean(axis=1)
        )
        list_of_derived.append('Atr_to_Vent')

    if vol_ratio:
        # Left-to-Right volume ratios
        df['Vol_LV_RV_Ratio'] = df['Vol_LV'] / df['Vol_RV']
        df['Vol_LA_RA_Ratio'] = df['Vol_LA'] / df['Vol_RA']
        df['norm_delta_Vol_LV'] = df['delta_Vol_LV'] / (df['Vol_LV'] - df['delta_Vol_LV'])
        df['norm_delta_Vol_RV'] = df['delta_Vol_RV'] / (df['Vol_RV'] - df['delta_Vol_RV'])
        df['norm_delta_Vol_LA'] = df['delta_Vol_LA'] / (df['Vol_LA'] - df['delta_Vol_LA'])
        df['norm_delta_Vol_RA'] = df['delta_Vol_RA'] / (df['Vol_RA'] - df['delta_Vol_RA'])
        list_of_derived.append('Vol_LV_RV_Ratio')
        list_of_derived.append('Vol_LA_RA_Ratio')
        list_of_derived.append('norm_delta_Vol')

    if symmetry:
        # Symmetry metrics
        df['Sym_Vol_LV_RV'] = (df['Vol_LV'] - df['Vol_RV']).abs()
        df['Sym_Vol_LA_RA'] = (df['Vol_LA'] - df['Vol_RA']).abs()
        list_of_derived.append('Sym_Vol')

    derived_cols = [c for c in df.columns if any(prefix in c for prefix in list_of_derived)]

    # Include the 'sex', 'condition', and 'hf_type' columns in the derived DataFrame
    # additional_cols = ['Sex', 'Condition', 'HF_type']
    # return df, df.set_index('Case')[derived_cols + additional_cols]
    
    # Set the index as 'Case' and include the derived and additional columns
    return df, df.set_index('Case')[derived_cols]

def summary_table(df, derived_df):
    # Define groups
    groups = {
        'All_M': (df['Sex']=='M'),
        'All_F': (df['Sex']=='F'),
        'C_M': ((df['Condition']=='C') & (df['Sex']=='M')),
        'C_F': ((df['Condition']=='C') & (df['Sex']=='F')),
        'HF_M': ((df['Condition']=='HF') & (df['Sex']=='M')),
        'HF_F': ((df['Condition']=='HF') & (df['Sex']=='F')),
        'HF-W_M': ((df['Condition']=='HF') & (df['HF_type']=='W') & (df['Sex']=='M')),
        'HF-W_F': ((df['Condition']=='HF') & (df['HF_type']=='W') & (df['Sex']=='F')),
        'HF-N_M': ((df['Condition']=='HF') & (df['HF_type']=='N') & (df['Sex']=='M')),
        'HF-N_F': ((df['Condition']=='HF') & (df['HF_type']=='N') & (df['Sex']=='F'))
    }
    summary = []
    all_metrics = [col for col in df.columns if col.startswith(('Age', 'Weight', 'Vol_','delta_Vol_','TAT_'))] + list(derived_df.columns)
    for grp, mask in groups.items():
        sub = df[mask]
        sub.nan_policy = 'omit'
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

def filtered_posthoc_tukey(df, outcome):
    comparisons = []

    # Within-sex HF vs C
    for sex in ['F', 'M']:
        g1 = df[(df['Sex'] == sex) & (df['Condition'] == 'HF')]
        g2 = df[(df['Sex'] == sex) & (df['Condition'] == 'C')]
        comparisons.append((f'{sex}_HF', f'{sex}_C', g1[outcome], g2[outcome]))

    # Within-condition M vs F
    for cond in ['C', 'HF']:
        g1 = df[(df['Sex'] == 'M') & (df['Condition'] == cond)]
        g2 = df[(df['Sex'] == 'F') & (df['Condition'] == cond)]
        # (f'M_{cond}', f'F_{cond}', g1[outcome], g2[outcome])
        comparisons.append((f'M_{cond}', f'F_{cond}', g1[outcome], g2[outcome]))

    records = []
    for group1_name, group2_name, g1, g2 in comparisons:
        # Perform t-test or another method if needed
        stat, pval = ttest_ind(g1.dropna(), g2.dropna(), equal_var=False)
        d = effect_size_cohen_d(g1.dropna(), g2.dropna())
        meandiff = g1.mean() - g2.mean()
        ci_low, ci_upp = norm.interval(0.95, loc=d, scale=0.1)  # Approximate CI, for plotting
        records.append({
            'group1': group1_name,
            'group2': group2_name,
            'meandiff': meandiff,
            'p-adj': pval,
            'lower': ci_low,
            'upper': ci_upp,
            'Cohen_d': d
        })

    return pd.DataFrame(records)


def effect_size_cohen_d(x, y):
    nx, ny = len(x), len(y)
    dof = nx + ny - 2
    pooled_sd = np.sqrt(((nx-1)*(x.std()**2) + (ny-1)*(y.std()**2)) / dof)
    return (x.mean() - y.mean()) / pooled_sd


def run_analysis(args):
    df = load_and_clean(args.csv_file, args.remove_excluded)
    important_metrics = METRICS_DICT['original']
    df, derived_df = derive_metrics(df)

    # Save derived metrics
    derived_df.to_csv(os.path.join(args.output_dir, derived_report_file))
    print(f'Saved to {derived_report_file}')

    # Full correlation matrix for heatmap
    # concatenate important metrics from df with derived metrics
    derived_reset = derived_df.reset_index()  
    df_metrics_to_corr = ( df[['Case'] + important_metrics].merge(derived_reset, on='Case', how='left'))
    df_metrics_to_corr = df_metrics_to_corr.drop(columns=['Case'])
    
    corr_matrix = df_metrics_to_corr.corr(method='pearson')  # or 'spearman' if you prefer
    corr_matrix.to_csv(os.path.join(args.output_dir, corr_matrix_file))
    print(f'Saved correlation matrix to {corr_matrix_file}')

    # Summary table
    summary = summary_table(df, derived_df)
    summary.to_csv(os.path.join(args.output_dir, summary_table_file), index=False)
    print(f'Saved to {summary_table_file}')

    # Levene's test for Vol_LV by Sex and Condition
    levene_results = {}
    for metric in important_metrics: 
        lev_sex = levene(df[df['Sex']=='M'][metric], df[df['Sex']=='F'][metric], nan_policy='omit')
        lev_cond = levene(df[df['Condition']=='HF'][metric], df[df['Condition']=='C'][metric], nan_policy='omit')
        levene_results[metric] = {
            'Sex': [lev_sex.statistic, lev_sex.pvalue],
            'Condition': [lev_cond.statistic, lev_cond.pvalue]
        }
    
    import json 
    with open(os.path.join(args.output_dir, 'levene.json'), 'w') as f:
        json.dump(levene_results, f, indent=4)
    # levene_df = pd.DataFrame(levene_results).T
    # levene_df.columns = ['Levene_Statistic', 'p-value']
    # levene_df.to_csv(os.path.join(args.output_dir, levene_test_results_file), index=True)
    # print(f'Saved Levene\'s test results to {levene_test_results_file}')

    # ANOVA and post-hoc
    outcomes = important_metrics + list(derived_df.columns)
    all_aov = []
    all_post = []
    for outcome in outcomes:
        aov = two_way_anova(df, outcome, args.adjust_age, args.adjust_weight)
        aov['Outcome'] = outcome
        all_aov.append(aov)
        post = filtered_posthoc_tukey(df, outcome)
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

    def create_cohen_d_per_measurement(list_of_comparisons) -> pd.DataFrame :
        """Create a dictionary of Cohen's d values for each comparison."""
        cohen_d_list = []
        for g1_identifier, g2_identifier, g1, g2 in list_of_comparisons:
            p = ttest_ind(g1.dropna(), g2.dropna(), equal_var=False).pvalue
            d = effect_size_cohen_d(g1, g2)
            n1, n2 = len(g1.dropna()), len(g2.dropna())
            se_d = np.sqrt((n1 + n2)/(n1*n2) + (d*d)/(2*(n1+n2)))
            lo, hi = norm.interval(0.95, loc=d, scale=se_d)

            # hi = np.clip(hi, -2, 2)  # Ensure CI bounds are within [-1, 1]
            # lo = np.clip(lo, -2, 2)  # Ensure CI bounds are within [-1, 1]

            cohen_d_list.append({
                'group1': g1_identifier,
                'group2': g2_identifier,
                'meandiff': g1.mean() - g2.mean(),
                'p-raw': p,
                'Cohen_d': d,
                'n1' : n1,
                'n2' : n2,
                'lower': lo,
                'upper': hi
            })
        
        this_measurement_posthoc_df =pd.DataFrame(cohen_d_list)
        this_measurement_posthoc_df['p-adj'] = multipletests(this_measurement_posthoc_df['p-raw'], method='fdr_bh')[1]
        return this_measurement_posthoc_df
        
    # Classic ANOVA and post-hoc
    classic_all_aov = []
    classic_all_post = []
    for outcome in outcomes:
        aov = two_way_anova(df, outcome, args.adjust_age, args.adjust_weight)
        aov['Outcome'] = outcome
        classic_all_aov.append(aov)

        p_int = aov.loc[aov['Effect']=='C(Sex):C(Condition)', 'PR(>F)'].values[0]
        if p_int < 0.05: 
            # Interaction *is* significant → do all four “simple effects”
            #   a) HF vs C within each sex
            #   b) M vs F within each condition
            comps = [
                (f"{sex}_HF", f"{sex}_C",
                 df.loc[(df.Sex==sex)&(df.Condition=='HF'), outcome],
                 df.loc[(df.Sex==sex)&(df.Condition=='C'),  outcome])
                for sex in ['F','M']
            ] + [
                (f"M_{cond}", f"F_{cond}",
                 df.loc[(df.Sex=='M')&(df.Condition==cond), outcome],
                 df.loc[(df.Sex=='F')&(df.Condition==cond), outcome])
                for cond in ['C','HF']
            ]

            # You can use plain t-tests + FDR, or do Tukey on the four cells:
            #   cell_labels = df['Sex'] + '_' + df['Condition']
            #   tukey = pairwise_tukeyhsd(df[outcome], cell_labels)
            #   post = pd.DataFrame(data=tukey.summary().data[1:],
            #                       columns=tukey.summary().data[0])
            #   # then compute Cohen’s d for those same pairs...

            # Here we’ll stick with t-tests + FDR:
            post = create_cohen_d_per_measurement(comps)
            
        else : 
            # Interaction non-sig → only two *marginal* comparisons
            #  a) HF vs C pooling across sexes
            #  b) M vs F pooling across conditions
            marginal = [
                ('HF', 'C',
                 df.loc[df.Condition=='HF', outcome],
                 df.loc[df.Condition=='C',  outcome]),
                ('M',  'F',
                 df.loc[df.Sex=='M', outcome],
                 df.loc[df.Sex=='F',  outcome]),
            ]
            post = create_cohen_d_per_measurement(marginal)

        post['Outcome'] = outcome
        classic_all_post.append(post)
    
    # Save classic results
    pd.concat(classic_all_aov).to_csv(os.path.join(args.output_dir, classic_anova_results_file), index=False)
    print(f'Saved to {classic_anova_results_file}')
    pd.concat(classic_all_post).to_csv(os.path.join(args.output_dir, classic_posthoc_results_file), index=False)
    print(f'Saved to {classic_posthoc_results_file}')

    # Correlations (mesh size vs activation)
    corr = []
    for mesh, act in [('N_Ventricles','TAT_V'),('N_Atria','TAT_A')]:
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
