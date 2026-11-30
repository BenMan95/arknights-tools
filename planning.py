import argparse
import json
import logging
from collections.abc import Callable
from typing import Any

from efficiency import calc_stages_efficiency
from models.custom import StageEfficiency
from models.penguin_stats import FarmingPlan, Item, PlannerConfig, Synthesis
from penguin_stats import get_farming_plan, get_item_map, get_stage_map

logger = logging.getLogger(__name__)


def main():
    handler = logging.StreamHandler()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    parser = argparse.ArgumentParser()
    parser.add_argument('-t', '--threshold', type=float, default=0.99)
    parser.add_argument('-e', '--exclusions', action='extend', nargs='*', default=[])
    args = parser.parse_args()

    data_str: str = input()
    json_data: dict[str, Any] = json.loads(data_str)
    planner_config: PlannerConfig = PlannerConfig.model_validate(json_data)

    item_map: dict[str, Item] = get_item_map()
    owned: dict[str, int] = {}
    required: dict[str, int] = {}
    for item_goal in planner_config.items:
        if item_goal.id not in item_map:
            logger.info(f'Item ID {item_goal.id} not found, skipping.')
            continue
        if item_map[item_goal.id].itemType not in ['MATERIAL', 'ARKPLANNER']:
            continue
        owned[item_goal.id] = item_goal.have
        required[item_goal.id] = item_goal.need

    exclusions: list[str] = args.exclusions
    efficiency_dict: dict[str, StageEfficiency] = {}
    attempts: int = 0
    plan: FarmingPlan | None = None
    while True:
        attempts += 1
        logger.info(f'Attempt {attempts}...')
        plan = get_farming_plan(owned, required, exclusions)

        stage_ids: list[str] = [stage.stageId for stage in plan.stages]
        new_stage_ids: list[str] = [
            stage_id for stage_id in stage_ids if stage_id not in efficiency_dict
        ]

        new_efficiency_dict: dict[str, StageEfficiency] = calc_stages_efficiency(new_stage_ids)
        for stage_id, stage_efficiency in new_efficiency_dict.items():
            efficiency_dict[stage_id] = stage_efficiency

        new_exclusions: list[str] = [
            stage_id
            for stage_id in new_stage_ids
            if efficiency_dict[stage_id].efficiency < args.threshold
        ]

        if not new_exclusions:
            break

        exclusions.extend(new_exclusions)
        are_is: str = 'are' if len(new_exclusions) > 1 else 'is'
        logger.info(f'{",".join(new_exclusions)} {are_is} inefficient, retrying.')

    print('=' * 25, 'PLAN', '=' * 25)

    stage_map = get_stage_map()
    sanity: int = plan.cost
    print(f'Farming: {sanity} sanity')
    for battle in plan.stages:
        stage_id: str = battle.stageId
        stage_code: str = stage_map[stage_id].code
        count: float = battle.count
        stage_efficiency: StageEfficiency = efficiency_dict[stage_id]
        efficiency: float = stage_efficiency.efficiency
        main_drop: str = stage_efficiency.main_drop
        main_rate = stage_efficiency.main_drop_efficiency / stage_efficiency.efficiency
        print(f'{stage_code} ({stage_id}) x {count}: {efficiency:.5f} ({main_rate:.1%} {main_drop})')

    print()

    print('Crafting:')
    key: Callable[[Synthesis], int] = lambda x: item_map[x.target].rarity
    syntheses: list[Synthesis] = sorted(plan.syntheses, key=key)
    for synthesis in syntheses:
        item_id: str = synthesis.target
        item_name: str = item_map[item_id].name_i18n.en
        rarity: int = item_map[item_id].rarity
        count: float = synthesis.count
        print(f'{item_name} (T{rarity}) x {count}')


if __name__ == '__main__':
    main()
