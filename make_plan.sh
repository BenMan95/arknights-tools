source .venv/bin/activate

python3 get_exclusions.py > data/exclusions.txt
python3 reserve_amounts.py -as | python3 planning.py -e $(cat data/exclusions.txt)
