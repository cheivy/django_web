# -*- coding: utf-8 -*-
"""MySQL 下把汉字字段改为二进制比较，避免排序规则把不同汉字当成同一个。

utf8mb4_unicode_ci 会按 Unicode 排序权重比较字符，部分兼容汉字/异体字
（例如 U+F900 与对应统一汉字）会被判定为相等，导致唯一索引冲突、
导入时丢字。改为 utf8mb4_bin 后按码位精确比较。
"""
from django.db import migrations


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor != 'mysql':
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            "ALTER TABLE char_info MODIFY `char` VARCHAR(32) "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL"
        )
        cursor.execute(
            "ALTER TABLE xiaozhuan22_history MODIFY `char` VARCHAR(10) "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL"
        )


class Migration(migrations.Migration):

    dependencies = [
        ('xiaozhuan22', '0005_remove_history_uniq_xiaozhuan_session_char_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
