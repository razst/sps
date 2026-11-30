from bunnet import Document
from typing import Optional

class Supplier(Document):
    id:str # this is the supplier's name as the collection key
    phone: Optional[str] = None # this is the supplier's phone number
    url: Optional[str] = None # this is the supplier's website url
    require_url:bool # this is a flag to indicate if the supplier requires a url for their products