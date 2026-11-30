import argparse
import logging

from efficiency import calc_stages_efficiency
from models.custom import StageEfficiency
from penguin_stats import get_stage_map

logger = logging.getLogger(__name__)


def main():
    handler = logging.StreamHandler()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    parser = argparse.ArgumentParser()
    parser.add_argument('-t', '--threshold', type=float, default=0.99)
    parser.add_argument('-u', '--untimed', action='store_false', dest='timed')
    args = parser.parse_args()

    stage_map = get_stage_map()
    results: dict[str, StageEfficiency] = calc_stages_efficiency(None, args.timed)
    summary: list[str] = []

    for stage_id, stage_efficiency in results.items():
        stage_code: str = stage_map[stage_id].code
        efficiency: float = stage_efficiency.efficiency

        if efficiency < args.threshold:
            print(stage_id)
        else:
            summary.append(f'{stage_code} ({stage_id}): {efficiency}')

    logger.info('Allowed stages:')
    for line in sorted(summary):
        logger.info(line)


if __name__ == '__main__':
    main()
