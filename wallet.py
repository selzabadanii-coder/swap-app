from datetime import datetime, timedelta

#we start defining the class named wallet:
#this class will track available credits and reservations by the student ID
class Wallet:
    welcome_credits = 15 # Each new wallet starts with 15 credits.
    unlock_opportunity_credits = 10 # we store the unlock cost for use by the unlock feature

    def __init__(self): #executed automatically when a new wallet is created
       # we store available credits by user Id and payments by transaction ID
        self.balances = {}
        self.transactions = {}

        #credit changes and other wallet affections
        self.history = []

        # sets up storage for opportunities, unlock and usage rewards
        self.opportunities = {}
        self.unlocked = set()
        self.usage_rewarded = set()

    def _record(self, user_id, amount, description): # records the credit change and the user's balance
        self.history.append({'user_id' : user_id , 'amount' : amount,
                             'description' : description, 'balance': self.balances[user_id]})

    def register(self, user_id): # prevents duplicates
        if user_id in self.balances:
            raise ValueError("Wallet already exists!")

        #gives the new user their welcome credits
        self.balances[user_id] = self.welcome_credits
        self._record(user_id, self.welcome_credits,'Welcome credits')

    def balance(self, user_id): #returns the available credits for a registered user
        if user_id not in self.balances:
            raise ValueError("Wallet does not exist!")
        return self.balances[user_id]

    def reserved_balance(self, user_id):
        #checks that the user exists before looking up their reservations
        self.balance(user_id)
        # Adds up credits the user has set aside in active reservations
        return sum(t['amount'] for t in self.transactions.values()
                   if t['payer'] == user_id and t['status'] == 'reserved')

    def get_history(self, user_id):
        #checks that the user exists before reading their history
        self.balance(user_id)
        #returns copies so callers can edit them without changing the saved log
        return [entry.copy() for entry in self.history if entry['user_id'] == user_id]

    def _check_payment(self, user_id, amount):
        #requires a positive whole number of credits
        if type(amount) is not int or amount <= 0:
            raise ValueError("Sorry, the amount must be a positive integer!")
        #verfies that the payer has enough available credits
        if self.balance(user_id) < amount:
            raise ValueError("Sorry, unfortunately the wallet balance is low!")

#called after the provider accepts the request:
    def reserve(self, transaction_id, payer, provider, amount = 10, now=None):
        # a unique Transaction ID and an existing provider account are required
        if transaction_id in self.transactions:
            raise ValueError("Transaction already exists!")
        self.balance(provider)
        if payer == provider:
            raise ValueError("You cannot pay yourself!")
        #validates the amount before deducting it from the payer's balance
        self._check_payment(payer,amount)
        self.balances[payer] -= amount

        # stores the reserved credits, an empty set of confirmations and the
        # creation time, passing now explicitly lets tests control the date
        self.transactions[transaction_id] = {'payer' : payer, 'provider' : provider,
                                             'amount' : amount,'status' : 'reserved',
                                             'confirmed':set(),
                                             'created' : now if now is not None else datetime.now()}
        #logs the deduction from the payer's available balance
        self._record(payer, -amount, f'Reserved: {transaction_id}')

    def _pending(self, transaction_id):
            #finds the transaction and require it to still be reserved
            t = self.transactions.get(transaction_id)
            if t is None or t['status'] != 'reserved':
                raise ValueError("No active reservation!")
            return t

    def confirm(self, transaction_id, user_id, now=None):
            #only the payer and the provider can confirm an active reservation
            t = self._pending(transaction_id)
            if user_id not in (t['payer'], t['provider']):
                raise ValueError('Not a participant')
           #refunds the payer if the confirmation comes at or after the deadline
            now = now if now is not None else datetime.now()
            if now >= t['created'] + timedelta(days=7):
                self.refund(transaction_id)
                raise ValueError("Reservation expired and refunded!")
            # set stores each user's confirmation only once
            t['confirmed'].add(user_id)
            # pays the provider as soon as both participants have confirmed
            if len(t['confirmed']) == 2:
                self.transfer(transaction_id)

    def transfer(self, transaction_id):
            #verifies that the reservation is active and both users have confirmed
            t = self._pending(transaction_id)
            if len(t['confirmed']) != 2:
                raise ValueError('Both participants must confirm')
          # Credit the provider and mark the transaction as completed
            self.balances[t['provider']] += t['amount']
            t['status'] = 'completed'
            #logs the payment for both users, the payer's balance changed at
            # reservation time, so their completion entry has an amount of 0
            self._record(t['provider'], t['amount'], f'Service payment: {transaction_id}')
            self._record(t['payer'], 0, f'Service completed: {transaction_id}')

    def refund(self, transaction_id):
            t = self._pending(transaction_id)
            self.balances[t['payer']] += t['amount']
            t['status'] = 'refunded'
            #logs the refund and the payer's updated balance
            self._record(t['payer'], t['amount'], f'Refund: {transaction_id}')

    def refund_expired(self, now=None):
            # returns the reserved credits to the payer and close the reservation
            now = now if now is not None else datetime.now()
            refunded = []
            for tid, t in self.transactions.items():
                if t['status'] == 'reserved' and now >= t['created'] + timedelta(days=7):
                    self.refund(tid)
                    refunded.append(tid)
            return refunded

#calls only after an external verfiication has succeeded
    def verify_opportunity(self, opportunity_id, provider):
            self.balance(provider)
            #prevents the same opportunity from earning credits twice
            if opportunity_id in self.opportunities:
                raise ValueError("Opportunity already verified!")
           # records the verified opportunity and award the provider 2 credits
            self.opportunities[opportunity_id] = provider
            self.balances[provider] += 2
            self._record(provider, 2, f'Verified opportunity: {opportunity_id}')

    def unlock(self, user_id, opportunity_id):
            #only verified opportunities can be unlocked:
            if opportunity_id not in self.opportunities:
                raise ValueError("Opportunity is not verified!")
            # providers cannot unlock opportunities they posted themselves.
            if self.opportunities[opportunity_id] == user_id:
                raise ValueError("Cannot unlock your own opportunity!")
            # stores unlocks by user and opportunity so each user pays only once
            key = (user_id, opportunity_id)
            if key in self.unlocked:
                raise ValueError("Opportunity already unlocked!")
            # checks that the user has enough credits, then charge the unlock fee
            self._check_payment(user_id, self.unlock_opportunity_credits)
            self.balances[user_id] -= self.unlock_opportunity_credits
            # saves the unlock and log the deduction in the user's wallet history
            self.unlocked.add(key)
            self._record(user_id, -self.unlock_opportunity_credits, f'Opportunity unlock: {opportunity_id}')

#only called after the app has confirmed that the user actually used the opportunity
    def confirm_usage(self, user_id, opportunity_id):
            if (user_id, opportunity_id) not in self.unlocked:
                raise ValueError("Opportunity must be unlocked first!")
            #for this MVP, each opportunity earns only one usage reward in total
            if opportunity_id in self.usage_rewarded:
                raise ValueError("Usage reward already paid!")
            provider = self.opportunities[opportunity_id]
            # awards 8 credits to the provider and marks the reward as paid
            self.balances[provider] += 8
            self.usage_rewarded.add(opportunity_id)
            # logs the reward in the provider's wallet history
            self._record(provider, 8, f'Confirmed opportunity usage: {opportunity_id}')

#example
if __name__ == '__main__':
    wallet = Wallet()
    wallet.register('S1')
    wallet.register('S2')
    print('Welcome:', wallet.balance('S1'))
     # sets aside 10 of S1's credits for a service provided by S2
    wallet.reserve('T1', 'S1', 'S2')
    print('Available:', wallet.balance('S1'), 'Reserved:', wallet.reserved_balance('S1'))

        # second confirmation triggers the transfer to S2.
    wallet.confirm('T1', 'S1')
    wallet.confirm('T1', 'S2')
    print('After transfer:', wallet.balance('S1'), wallet.balance('S2'))
        # Record S1's opportunity as verified and award S1 2 credits
    wallet.verify_opportunity('O1', 'S1')
        # S2 spends 10 credits to unlock O1. Confirmed usage earns S1 8 credits
    wallet.unlock('S2', 'O1')
    wallet.confirm_usage('S2', 'O1')
    print('After opportunity:', wallet.balance('S1'), wallet.balance('S2'))

        # Show the wallet events recorded for S1.
    print('History:', wallet.get_history('S1'))



