set -e; cd /home/claude/gen; export PYTHONHASHSEED=0; O=/mnt/user-data/outputs/Power-PCB
python3 lugzone.py 2>&1 | grep -vE "Warn|leak" | head -1
python3 drcsum.py 2>&1 | grep -vE "Warn|leak"
bash fab.sh > /dev/null
python3 jlc_bom.py 2>&1 | grep -v Warn
python3 figs_pcb.py 2>&1 | grep -E '"tracks"'
python3 figs.py | tail -1
./make3d.sh 2>&1 | grep -E "wrote|could" | head
python3 thermal.py | tail -1
python3 doc.py | tail -1
