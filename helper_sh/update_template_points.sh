set -euo pipefail

if [ $# -lt 1 ] ; then
    >&2 echo 'Insufficient arguments supplied'
    >&2 echo 'Usage: update_template_points CASE_DIR '
    exit 1
fi


# Get the directory of the current script
MY_DIR=$(dirname "$(realpath "$0")")
ROOT_DIR=$(realpath "$MY_DIR/../")
SCRIPTS_DIR="$ROOT_DIR/cemrg_heartbuilder/segmentation/scripts"

BASE_DIR=$1
TEMPLATE_DIR="$BASE_DIR/parfiles/apex_septum_templates"

# Get list of candidate files
files=("$TEMPLATE_DIR"/*)
echo "Select a file to update:"
for i in "${!files[@]}"; do
    fname=$(basename "${files[$i]}")
    echo "$((i + 1)). $fname"
done

read -p "Enter the number of the file to update: " selection
index=$((selection - 1))

if [ "$index" -lt 0 ] || [ "$index" -ge "${#files[@]}" ]; then
    echo "Invalid selection"
    exit 1
fi

selected_file="${files[$index]}"
filename=$(basename "$selected_file")
echo "You selected: $filename"

# Show current content
echo "Current content of $selected_file:"
cat "$selected_file"
echo ""

# Ask for new value
read -p "Enter the new value to replace the last line: " new_value

# Update template file
sed -i "\$c\\$new_value" "$selected_file"
echo "Updated template file: $selected_file"
# Find and update all other matching files in BASE_DIR
echo "Searching and updating other instances of $filename..."
find "$BASE_DIR" -type f -name "$filename" ! -path "$TEMPLATE_DIR/*" | while read -r match; do
    echo "Updating $match"
    sed -i "\$c\\$new_value" "$match"
done

echo "All done!"
