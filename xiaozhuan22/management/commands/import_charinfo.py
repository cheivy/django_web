# -*- coding: utf-8 -*-
"""把汉字资料 JSON 导入 CharInfo 表（可重复执行，按 char 覆盖更新）。"""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from xiaozhuan22.models import CharInfo

DEFAULT_PATH = Path(settings.BASE_DIR) / 'data_src' / 'preview_merged.json'
UPDATE_FIELDS = ['index', 'strokes', 'radicals', 'frequency', 'structure', 'pinyin', 'description']


class Command(BaseCommand):
    help = '把 preview_merged.json 中的汉字资料导入或更新到 CharInfo 表'

    def add_arguments(self, parser):
        parser.add_argument('--path', default=str(DEFAULT_PATH), help='汉字资料 JSON 文件路径')
        parser.add_argument('--batch-size', type=int, default=500, help='批量写入条数')

    def handle(self, *args, **options):
        path = Path(options['path'])
        if not path.exists():
            raise CommandError(f'找不到数据文件：{path}')

        with path.open(encoding='utf-8') as f:
            records = json.load(f)
        if not isinstance(records, list) or not records:
            raise CommandError('数据文件格式不正确：应为非空 JSON 数组')

        objs = []
        for item in records:
            char = str(item.get('char') or '').strip()
            if len(char) != 1:
                continue
            objs.append(CharInfo(
                char=char,
                index=int(item.get('index') or 0),
                strokes=int(item.get('strokes') or 0),
                radicals=(item.get('radicals') or '')[:20],
                frequency=int(item.get('frequency') or 0),
                structure=(item.get('structure') or '')[:20],
                pinyin=item.get('pinyin') or [],
                description=item.get('description') or '暂无简介。',
            ))

        if not objs:
            raise CommandError('数据文件中没有可导入的汉字记录')

        with transaction.atomic():
            create_kwargs = {
                'batch_size': options['batch_size'],
                'update_conflicts': True,
                'update_fields': UPDATE_FIELDS,
            }
            # unique_fields 仅 SQLite/PostgreSQL 支持；MySQL 走自身的唯一键
            if connection.vendor in ('sqlite', 'postgresql'):
                create_kwargs['unique_fields'] = ['char']
            CharInfo.objects.bulk_create(objs, **create_kwargs)

        total = CharInfo.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f'导入完成：{len(objs)} 条，当前表内共 {total} 条'
        ))
        if total < len(objs):
            self.stderr.write(self.style.WARNING(
                f'注意：写入 {len(objs)} 条，但表内只有 {total} 条。'
                'MySQL 下通常是 char 字段的排序规则把不同汉字视为相同，'
                '请改为 utf8mb4_bin（见迁移 0006）后重新导入。'
            ))
