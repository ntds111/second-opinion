# Wait for a distil job (distil-cli references/execution/cli.md § Wait for a job).
# Only change: jq is not installed here, so python3 reads the status field.
group=$1
id=$2
field=status
if [ "$group" = deployment ]; then
  field=deployment_status
fi
for attempt in 1 2 3 4 5 6 7 8; do
  raw=$(distil "$group" status --output json "$id" 2>&1)
  status=$(printf '%s' "$raw" | python3 -I -c "import json,sys
try: print(json.load(sys.stdin).get('$field') or '')
except Exception: print('')" 2>/dev/null)
  case "$status" in
    JOB_SUCCESS) echo "$status"; exit 0 ;;
    JOB_FAILURE|JOB_STOPPED) echo "$status"; exit 1 ;;
  esac
  sleep 60
done
echo "${status:-no status read (last reply: ${raw:0:200})}: still running after 8 minutes"
exit 2
