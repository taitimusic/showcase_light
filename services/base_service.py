class BaseService:
    def __init__(self, repository, context):
        self.repository = repository
        self.context = context

    def get_all(self):
        site_id = self.context.current_site_id
        if site_id is None:
            return []
        return self.repository.get_all(site_id=site_id)

    def search(self, keyword: str):
        site_id = self.context.current_site_id
        return self.repository.search(keyword, site_id=site_id)
