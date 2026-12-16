from bunnet import Document
from typing import Optional
from datetime import datetime

class Order(Document):
    project:str # this is the project name that the order belongs to
    supplier:str # this is the supplier name that the order belongs to
    worker:str # this is the worker name that created the order
    product_name:str # this is the product name that the order is for
    amount:int # this is the amount of the product that the order is for
    notes:Optional[str] # this is any notes that the worker wants to add to the order
    url:Optional[str] # this is the url of the product that the order is for
    picture_url:Optional[str] = None
    is_orgent:bool # this is a flag to indicate if the order is orgent
    status:str # can be "מחכה לאישור", "מחכה להזמנה", "הוזמן", "הגיע", "בוטל"
    order_date:datetime # the local time when the order was added
