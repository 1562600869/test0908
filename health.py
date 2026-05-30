#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime, timedelta
from collections import defaultdict

DATA_FILE = os.path.expanduser("~/.health_daily.json")

MOOD_OPTIONS = ["好", "一般", "差"]


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"records": {}, "goals": {}}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def validate_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"日期格式错误: {date_str}, 请使用 YYYY-MM-DD 格式")


def validate_sleep(value_str):
    try:
        value = float(value_str)
    except ValueError:
        raise argparse.ArgumentTypeError(f"睡眠时长必须是数字: {value_str}")
    if not (0 < value <= 24):
        raise argparse.ArgumentTypeError(f"睡眠时长必须在0~24之间: {value}")
    return value


def validate_mood(value_str):
    if value_str not in MOOD_OPTIONS:
        raise argparse.ArgumentTypeError(f"心情只能是: {'/'.join(MOOD_OPTIONS)}，收到: {value_str}")
    return value_str


def cmd_log(args):
    data = load_data()
    date_str = args.date.strftime("%Y-%m-%d")

    record = data["records"].get(date_str, {})

    if args.sleep is not None:
        record["sleep"] = args.sleep
    if args.water is not None:
        record["water"] = args.water
    if args.exercise is not None:
        record["exercise"] = args.exercise
    if args.mood is not None:
        record["mood"] = args.mood
    if args.weight is not None:
        record["weight"] = args.weight

    data["records"][date_str] = record
    save_data(data)

    print(f"✓ 已记录 {date_str} 的健康数据")

    goals = data.get("goals", {})
    check_goals(record, goals)


def check_goals(record, goals):
    if not goals:
        return

    print("\n目标达成情况:")
    for metric, goal in goals.items():
        if metric in record:
            value = record[metric]
            reached = value >= goal
            status = "✓ 达标" if reached else "✗ 未达标"
            bar = "█" * int(min(value / goal * 10, 10))
            print(f"  {metric:8s}: {value:6.1f} / {goal:6.1f} |{bar:<10s}| {status}")


def cmd_week(args):
    data = load_data()
    records = data["records"]

    today = datetime.now().date()
    monday = today - timedelta(days=today.weekday())

    print("=" * 80)
    print(f"本周健康汇总 ({monday.strftime('%Y-%m-%d')} ~ {today.strftime('%Y-%m-%d')})")
    print("=" * 80)

    headers = ["日期", "星期", "睡眠(h)", "饮水(ml)", "运动(min)", "体重(kg)", "心情"]
    print(f"{'日期':12s} {'星期':6s} {'睡眠(h)':8s} {'饮水(ml)':10s} {'运动(min)':10s} {'体重(kg)':9s} {'心情':6s}")
    print("-" * 80)

    week_data = defaultdict(list)
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]

    for i in range(7):
        day = monday + timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")
        record = records.get(date_str, {})

        sleep = record.get("sleep", "-")
        water = record.get("water", "-")
        exercise = record.get("exercise", "-")
        weight = record.get("weight", "-")
        mood = record.get("mood", "-")

        if sleep != "-":
            week_data["sleep"].append(sleep)
        if water != "-":
            week_data["water"].append(water)
        if exercise != "-":
            week_data["exercise"].append(exercise)
        if weight != "-":
            week_data["weight"].append(weight)

        sleep_str = f"{sleep:6.1f}" if sleep != "-" else f"{sleep:6s}"
        water_str = f"{water:8.0f}" if water != "-" else f"{water:8s}"
        exercise_str = f"{exercise:8.0f}" if exercise != "-" else f"{exercise:8s}"
        weight_str = f"{weight:7.1f}" if weight != "-" else f"{weight:7s}"

        is_today = " *" if day == today else ""

        print(f"{date_str:12s} {weekdays[i]:6s} {sleep_str:8s} {water_str:10s} {exercise_str:10s} {weight_str:9s} {mood:6s}{is_today}")

    print("-" * 80)

    print("\n平均值:")
    for metric, values in week_data.items():
        if values:
            avg = sum(values) / len(values)
            metric_name = {
                "sleep": "睡眠(h)",
                "water": "饮水(ml)",
                "exercise": "运动(min)",
                "weight": "体重(kg)"
            }.get(metric, metric)
            print(f"  {metric_name}: {avg:.1f}")

    mood_counts = defaultdict(int)
    for i in range(7):
        day = monday + timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")
        record = records.get(date_str, {})
        mood = record.get("mood")
        if mood:
            mood_counts[mood] += 1

    if mood_counts:
        print("\n心情统计:")
        for mood in ["好", "一般", "差"]:
            if mood_counts.get(mood, 0) > 0:
                print(f"  {mood}: {mood_counts[mood]} 天")


def cmd_trend(args):
    data = load_data()
    records = data["records"]
    metric = args.metric

    today = datetime.now().date()
    dates = []
    values = []

    for i in range(13, -1, -1):
        day = today - timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")
        record = records.get(date_str, {})
        value = record.get(metric)

        dates.append(date_str[5:])
        values.append(value)

    valid_values = [v for v in values if v is not None]
    if not valid_values:
        print(f"最近14天没有 {metric} 的数据")
        return

    min_val = min(valid_values)
    max_val = max(valid_values)
    range_val = max_val - min_val if max_val != min_val else 1

    metric_name = {
        "sleep": "睡眠(h)",
        "water": "饮水(ml)",
        "exercise": "运动(min)",
        "weight": "体重(kg)"
    }.get(metric, metric)

    print(f"\n最近14天 {metric_name} 趋势")
    print("=" * 60)

    height = 10
    for row in range(height, -1, -1):
        threshold = min_val + (range_val * row / height)
        line = f"{threshold:6.1f} | "
        for v in values:
            if v is None:
                line += "  "
            elif v >= threshold:
                line += "█ "
            else:
                line += "  "
        print(line)

    print("       " + "-" * 30)
    date_line = "         "
    for d in dates:
        date_line += d + " "
    print(date_line)

    print("\n数据点:")
    for d, v in zip(dates, values):
        v_str = f"{v:.1f}" if v is not None else "-"
        print(f"  {d}: {v_str}")


def cmd_streak(args):
    data = load_data()
    records = data["records"]

    if not records:
        print("还没有任何打卡记录")
        return

    today = datetime.now().date()
    streak = 0

    today_str = today.strftime("%Y-%m-%d")
    if today_str in records:
        check_date = today
    else:
        check_date = today - timedelta(days=1)

    while check_date.strftime("%Y-%m-%d") in records:
        streak += 1
        check_date = check_date - timedelta(days=1)

    today_logged = today_str in records
    latest_date_str = today_str if today_logged else (today - timedelta(days=1)).strftime("%Y-%m-%d")
    latest_has_record = latest_date_str in records

    print(f"当前连续打卡: {streak} 天")
    if latest_has_record:
        print(f"最近打卡日期: {latest_date_str}")
    else:
        date_strs_sorted = sorted(records.keys(), reverse=True)
        if date_strs_sorted:
            print(f"最近打卡日期: {date_strs_sorted[0]}")

    if not today_logged and streak > 0:
        print("今天尚未打卡，当前连续天数从昨天起算")
    elif today_logged:
        print("✓ 今天已打卡，继续保持！")
    elif streak == 0:
        print("⚠️  连续打卡已中断")

    if streak >= 7:
        print(f"🎉 太棒了！连续打卡超过一周！")


def cmd_goal(args):
    data = load_data()
    goals = data.get("goals", {})

    if args.sleep is not None:
        goals["sleep"] = args.sleep
    if args.water is not None:
        goals["water"] = args.water
    if args.exercise is not None:
        goals["exercise"] = args.exercise

    data["goals"] = goals
    save_data(data)

    print("✓ 已更新每日目标:")
    for metric, value in goals.items():
        metric_name = {
            "sleep": "睡眠(h)",
            "water": "饮水(ml)",
            "exercise": "运动(min)"
        }.get(metric, metric)
        print(f"  {metric_name}: {value}")


def main():
    parser = argparse.ArgumentParser(description="健康打卡自我管理工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    log_parser = subparsers.add_parser("log", help="记录每日健康数据")
    log_parser.add_argument("--date", type=validate_date, default=datetime.now().date(),
                            help="日期 (YYYY-MM-DD)，默认今天")
    log_parser.add_argument("--sleep", type=validate_sleep, help="睡眠小时数(0~24)")
    log_parser.add_argument("--water", type=float, help="饮水毫升数")
    log_parser.add_argument("--exercise", type=float, help="运动分钟数")
    log_parser.add_argument("--mood", type=validate_mood, help="心情: 好/一般/差")
    log_parser.add_argument("--weight", type=float, help="体重(kg)")
    log_parser.set_defaults(func=cmd_log)

    week_parser = subparsers.add_parser("week", help="本周汇总")
    week_parser.set_defaults(func=cmd_week)

    trend_parser = subparsers.add_parser("trend", help="指标趋势")
    trend_parser.add_argument("--metric", required=True,
                              choices=["sleep", "water", "exercise", "weight"],
                              help="指标类型")
    trend_parser.set_defaults(func=cmd_trend)

    streak_parser = subparsers.add_parser("streak", help="连续打卡天数")
    streak_parser.set_defaults(func=cmd_streak)

    goal_parser = subparsers.add_parser("goal", help="设置每日目标")
    goal_parser.add_argument("--sleep", type=float, help="目标睡眠小时")
    goal_parser.add_argument("--water", type=float, help="目标饮水毫升")
    goal_parser.add_argument("--exercise", type=float, help="目标运动分钟")
    goal_parser.set_defaults(func=cmd_goal)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
