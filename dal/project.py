from bunnet import Document

class Project(Document):
    id:str # this is the project's name as the collection key
    owner:str # this is the worker's name of the owner of the project