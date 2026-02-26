from services.base_service import BaseService


class ItemService(BaseService):
    def create_item(self, name: str, url: str = None, platform: str = None, price: str = None, description: str = None):
        from models.item import Item

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        item = Item(
            site_id=site_id,
            name=name,
            url=url,
            platform=platform,
            price=price,
            description=description,
        )
        return self.repository.create(item)
