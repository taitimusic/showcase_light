class SiteService:
    def __init__(self, repository):
        self.repository = repository

    def get_all(self):
        return self.repository.get_all()

    def create_site(self, name: str, domain: str, subtitle: str = None, description: str = None):
        from models.site import Site

        site = Site(name=name, domain=domain, subtitle=subtitle, description=description)
        return self.repository.create(site)
