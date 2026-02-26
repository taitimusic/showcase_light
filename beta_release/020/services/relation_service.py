from services.context_manager import ContextManager


class RelationService:
    RELATION_CHARA_MEDIA = "chara_media"
    RELATION_ITEM_MEDIA = "item_media"
    SOURCE_CHARA = "chara"
    SOURCE_ITEM = "item"
    TARGET_MEDIA = "media"

    def __init__(self, relation_repo, context: ContextManager):
        self.repo = relation_repo
        self.context = context

    def get_by_source(self, source_type: str, source_id: int):
        return self.repo.get_by_source(source_type, source_id)

    def link_media_to_chara(self, chara_id: int, media_id: int) -> None:
        from models.relation import Relation

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        existing = self.repo.get_by_link(
            self.SOURCE_CHARA,
            chara_id,
            self.TARGET_MEDIA,
            media_id,
            self.RELATION_CHARA_MEDIA,
        )
        if existing:
            return
        relation = Relation(
            site_id=site_id,
            relation_type=self.RELATION_CHARA_MEDIA,
            source_type=self.SOURCE_CHARA,
            source_id=chara_id,
            target_type=self.TARGET_MEDIA,
            target_id=media_id,
        )
        self.repo.create(relation)

    def unlink_media_from_chara(self, chara_id: int, media_id: int) -> None:
        existing = self.repo.get_by_link(
            self.SOURCE_CHARA,
            chara_id,
            self.TARGET_MEDIA,
            media_id,
            self.RELATION_CHARA_MEDIA,
        )
        if existing:
            self.repo.delete(existing)

    def get_media_ids_for_chara(self, chara_id: int) -> list[int]:
        relations = self.repo.get_by_source(self.SOURCE_CHARA, chara_id)
        return [
            relation.target_id
            for relation in relations
            if relation.target_type == self.TARGET_MEDIA
            and relation.relation_type == self.RELATION_CHARA_MEDIA
        ]

    def get_chara_ids_for_media(self, media_id: int) -> list[int]:
        relations = self.repo.get_by_target(self.TARGET_MEDIA, media_id)
        return [
            relation.source_id
            for relation in relations
            if relation.source_type == self.SOURCE_CHARA
            and relation.relation_type == self.RELATION_CHARA_MEDIA
        ]

    def get_item_ids_for_media(self, media_id: int) -> list[int]:
        relations = self.repo.get_by_target(self.TARGET_MEDIA, media_id)
        return [
            relation.source_id
            for relation in relations
            if relation.source_type == self.SOURCE_ITEM
            and relation.relation_type == self.RELATION_ITEM_MEDIA
        ]

    def link_media_to_item(self, item_id: int, media_id: int) -> None:
        from models.relation import Relation

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        existing = self.repo.get_by_link(
            self.SOURCE_ITEM,
            item_id,
            self.TARGET_MEDIA,
            media_id,
            self.RELATION_ITEM_MEDIA,
        )
        if existing:
            return
        relation = Relation(
            site_id=site_id,
            relation_type=self.RELATION_ITEM_MEDIA,
            source_type=self.SOURCE_ITEM,
            source_id=item_id,
            target_type=self.TARGET_MEDIA,
            target_id=media_id,
        )
        self.repo.create(relation)

    def get_media_ids_for_item(self, item_id: int) -> list[int]:
        relations = self.repo.get_by_source(self.SOURCE_ITEM, item_id)
        return [
            relation.target_id
            for relation in relations
            if relation.target_type == self.TARGET_MEDIA
            and relation.relation_type == self.RELATION_ITEM_MEDIA
        ]

    def unlink_media_from_item(self, item_id: int, media_id: int) -> None:
        existing = self.repo.get_by_link(
            self.SOURCE_ITEM,
            item_id,
            self.TARGET_MEDIA,
            media_id,
            self.RELATION_ITEM_MEDIA,
        )
        if existing:
            self.repo.delete(existing)
