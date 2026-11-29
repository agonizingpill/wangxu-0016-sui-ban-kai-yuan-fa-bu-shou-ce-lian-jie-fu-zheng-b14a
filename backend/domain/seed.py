"""Install the Rivercopy release docket and its archived offline guide exports."""
from domain.contracts import GuideInput
from domain.guide_index import install

MIGRATION = """# Rivercopy migrations
## 迁移游标检查点 {#checkpoint-resume}
从 2.4 版本恢复同步游标前，先备份检查点文件并记录存储桶版本。恢复任务生成新的批次凭据。
## 包版本钉住 {#pin-package}
通过锁定 Rivercopy 的二进制包版本稳定文档导出环境。记录镜像摘要交给当班值守。
"""


def seed(conn):
    conn.execute(
        """
        INSERT INTO handbook_branches(code,product,maintainer) VALUES
            ('river-2.4','Rivercopy 同步工具','admin'), ('river-3.0','Rivercopy 同步工具','admin')
        ON CONFLICT (code) DO NOTHING
        """
    )
    conn.execute(
        """
        INSERT INTO handbook_releases(code,branch,version,created_by)
        VALUES ('RC-248','river-2.4','2.4.8','operator')
        ON CONFLICT (code) DO NOTHING
        """
    )
    conn.execute(
        """
        INSERT INTO retired_links(code,release_code,locale,old_path,old_fragment,context,recorded_by)
        VALUES ('OLD-CURSOR','RC-248','zh-CN','/guide/legacy/sync.md','old-cursor',
                '升级前备份同步游标检查点文件，记录存储桶版本，再用批次凭据恢复同步游标。','operator')
        ON CONFLICT (code) DO NOTHING
        """
    )
    for branch, revision in (("river-2.4", "7ac2481"), ("river-3.0", "9dc3001")):
        install(conn, GuideInput(
            branch=branch, locale="zh-CN", path="/guide/ops/migration.md",
            source_revision=revision, markdown=MIGRATION,
        ))
