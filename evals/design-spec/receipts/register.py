"""Disposable returns scanner used by the recurring-failure exercise."""


class Desk:
    def __init__(self):
        self.current = {'New8': 'current receipt'}
        self.archive = {'Ab7': 'first archived receipt', 'ab7': 'second archived receipt'}
        self.sent = []

    def find(self, code):
        return self.current.get(code)

    def resend_receipt(self, code):
        receipt = self.find(code)
        if receipt is None:
            receipt = self.archive.get(code)
        if receipt is not None:
            self.sent.append(receipt)
        return receipt


def scan(code, desk):
    receipt = desk.find(code)
    if receipt is not None:
        return receipt
    return desk.archive.get(code)
