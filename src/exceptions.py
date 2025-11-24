class MyBaseException(Exception):
    pass


class UserNotFoundError(MyBaseException):
    pass


class UserAlreadyLockedError(MyBaseException):
    pass
