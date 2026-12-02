#!/bin/bash
# usage: bash run.sh LIST TOOL OUT     plain loop, no AI: one tool per page, retry once on a crash
cd /home/user/tools
while read -r id page; do
  [ -z "$id" ] && continue
  s=$(date +%s)
  w=$(SWITCH_RESULTS=$3 timeout 90 python3 $2 "$id" "$page" 2>/dev/null | tail -1)
  if [ "$w" != "POSITIVE" ] && [ "$w" != "FALSE" ]; then
    w=$(SWITCH_RESULTS=$3 timeout 90 python3 $2 "$id" "$page" 2>/dev/null | tail -1)
    [ "$w" != "POSITIVE" ] && [ "$w" != "FALSE" ] && echo "$id | failed twice" >> $3
  fi
  echo "$id $w $(( $(date +%s)-s ))s" >> $3.times
done < $1
echo DONE >> $3.times
