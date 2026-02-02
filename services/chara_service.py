from services.base_service import BaseService


class CharaService(BaseService):
    def create_chara(self, name: str, description: str = None):
        from models.chara import Chara

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        chara = Chara(site_id=site_id, name=name, description=description)
        return self.repository.create(chara)

    def delete_chara(self, chara_id: int) -> None:
        chara = self.repository.get_by_id(chara_id)
        if chara:
            self.repository.delete(chara)
