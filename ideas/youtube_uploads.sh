#!/usr/bin/env bash
# Print every video on this channel's YouTube: one line per video, then "<n> videos":
#   UPLOAD <tab> id <tab> date <tab> privacy <tab> length <tab> title
#   STATS <tab> id <tab> views=N <tab> likes=N <tab> comments=N   (right after each UPLOAD line; the data for new ideas)
#   TEXT <tab> id <tab> {"title", "description", "tags"} as one line of JSON (the live texts, as the owner may have edited them)
# Every date is UTC, e.g. 2026-11-27T18:00:00Z (YouTube's publishAt, the release time, for a scheduled video;
# publishedAt otherwise): convert it to Europe/Berlin before comparing it with a posting slot or with a
# publish_at in post.json (Central European time).
# It runs the publishing workflow (.github/workflows/publish.yml, "Publish videos") in its read-only "uploads"
# mode (nothing is posted) and reads that run's log. The hub lists only the channel in publish/config.json and
# refuses any other (its channel lock); its "not set up" and ERROR lines are passed through.
# Only this workflow's runs are watched (the actions/workflows/<file>/runs endpoint), so a run of another
# workflow is never mistaken for the lookup. The uploads mode has a concurrency group of its own per run,
# so it never waits behind a posting run. If the run does not start, fails or does not finish in time,
# it tries once more with a longer wait.
#   ideas/youtube_uploads.sh            (repository taken from the git remote)
#   ideas/youtube_uploads.sh owner/repo
set -euo pipefail
repo="${1:-$(git remote get-url origin | sed -E 's#.*github.com[:/]##; s#\.git$##')}"
wf=publish.yml
runs="repos/$repo/actions/workflows/$wf/runs?event=workflow_dispatch&per_page=1"

attempt() {   # $1 = 4-second checks while waiting for the run to start, $2 = 5-second checks while it runs
  local before run st="" job out
  before=$(gh api "$runs" --jq '.workflow_runs[0].id // 0') || return 1
  gh api -X POST "repos/$repo/actions/workflows/$wf/dispatches" -f ref=main -f 'inputs[mode]=uploads' >/dev/null || return 1
  run=$before
  for _ in $(seq 1 "$1"); do sleep 4; run=$(gh api "$runs" --jq '.workflow_runs[0].id // 0') || run=$before; [ "$run" != "$before" ] && break; done
  [ "$run" != "$before" ] || { echo "The uploads run did not start." >&2; return 1; }
  for _ in $(seq 1 "$2"); do st=$(gh api "repos/$repo/actions/runs/$run" --jq .status) || st=""; [ "$st" = completed ] && break; sleep 5; done
  [ "$st" = completed ] || { echo "The uploads run $run did not finish in time." >&2; return 1; }
  [ "$(gh api "repos/$repo/actions/runs/$run" --jq .conclusion)" = success ] || { echo "The uploads run $run did not succeed." >&2; return 1; }
  job=$(gh api "repos/$repo/actions/runs/$run/jobs" --jq '.jobs[0].id') || return 1
  out=$(gh api "repos/$repo/actions/jobs/$job/logs" | grep -E "UPLOAD|STATS|TEXT|videos$|not set up|ERROR" | sed -E 's/^[0-9TZ:.-]+ //') || true
  [ -n "$out" ] || { echo "The uploads run $run printed no list." >&2; return 1; }
  printf '%s\n' "$out"
}

attempt 30 60 || { echo "Trying once more with a longer wait ..." >&2; sleep 30; attempt 60 180; } \
  || { echo "Could not read the upload list; try again in a few minutes." >&2; exit 1; }
