#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: report-quick-run.sh PATH_TO_REPORT_FILE' 
    exit 1
fi

# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/")

REPORT=$1
REPORT_DIR=$(dirname "$REPORT")

## get format if given as second argument
if [ $# -gt 1 ]; then
    FORMAT=$2
else
    FORMAT="pdf"
fi


CMD="python $ROOT_DIR/examples/comprehensive_analysis.py $REPORT "
echo "## Creating measurements and derived reports ##"
echo $CMD
eval $CMD

echo 
CMD="python $ROOT_DIR/examples/plot_cardiac_distributions.py --input-file $REPORT --derived-csv $REPORT_DIR/derived_report.csv --format $FORMAT"
echo "## Cardiac Distributions Plots ##"
echo $CMD
eval $CMD

echo 
CMD="python $ROOT_DIR/examples/plot_cardiac_effects.py --input-file $REPORT --derived-csv $REPORT_DIR/derived_report.csv --format $FORMAT --posthoc-csv $REPORT_DIR/posthoc_results.csv --mesh-corr-csv $REPORT_DIR/mesh_activation_correlations.csv --corr-matrix-csv $REPORT_DIR/correlation_matrix.csv"
echo "## Cardiac Effects Plots ##"
echo $CMD
eval $CMD

echo 
echo "RESULTS in: $REPORT_DIR"

