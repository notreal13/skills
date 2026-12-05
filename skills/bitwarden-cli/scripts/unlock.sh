#!/usr/bin/env bash
set +x
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 || $1 != /* ]]; then
  printf '%s\n' 'Использование: unlock.sh /абсолютный/каталог/сессии' >&2
  exit 2
fi

session_dir=$1
fifo="$session_dir/session.fifo"
if [[ ! -p "$fifo" || -L "$fifo" ]]; then
  printf '%s\n' 'Процесс Bitwarden сейчас не ожидает разблокировки.' >&2
  exit 1
fi

if (( $# == 1 )); then
  bw_path=$(type -P bw) || { printf '%s\n' 'Команда bw недоступна.' >&2; exit 1; }
  script_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
  /usr/bin/osascript - "$script_dir/unlock.sh" "$session_dir" "$bw_path" <<'APPLESCRIPT'
on run argv
    set commandText to "/bin/bash " & quoted form of (item 1 of argv) & " " & quoted form of (item 2 of argv) & " " & quoted form of (item 3 of argv)
    tell application "Terminal"
        do script commandText
        activate
    end tell
end run
APPLESCRIPT
  exit
fi

bw_path=$2
if [[ $bw_path != /* || ! -x $bw_path ]]; then
  printf '%s\n' 'Исполняемый файл bw недоступен.' >&2
  exit 1
fi

unset agent_bw_session
agent_bw_session=$("$bw_path" unlock --raw)
if [[ -z "$agent_bw_session" ]]; then
  printf '%s\n' 'Bitwarden не выдал ключ сессии.' >&2
  exit 1
fi
printf '%s\n' "$agent_bw_session" | /usr/bin/perl -MFcntl=O_WRONLY,O_NONBLOCK,O_NOFOLLOW -e '
  my $key = <STDIN>;
  defined($key) or die "Ключ сессии отсутствует.\n";
  my $pipe;
  sysopen($pipe, $ARGV[0], O_WRONLY | O_NONBLOCK | O_NOFOLLOW) && -p $pipe
    or die "Процесс больше не ожидает разблокировки.\n";
  print {$pipe} $key and close $pipe or die "Ошибка передачи ключа сессии.\n";
' "$fifo"
unset agent_bw_session
printf '%s\n' 'Ключ сессии передан.'
