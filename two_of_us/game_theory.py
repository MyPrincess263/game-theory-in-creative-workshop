"""Petit moteur de theorie des jeux 2x2.
Les scenarios s'en servent pour CALCULER les gains, la dominance, l'equilibre de Nash
et l'optimalite de Pareto : rien n'est etiquete "a la main"."""


class Game2x2:
    def __init__(self, row_actions, col_actions, payoffs):
        self.actions = (tuple(row_actions), tuple(col_actions))
        self.payoffs = dict(payoffs)  # (action_ligne, action_colonne) -> (gain_ligne, gain_colonne)

    def payoff(self, a, b):
        return self.payoffs[(a, b)]

    def _pay(self, player, mine, other):
        return self.payoffs[(mine, other)][0] if player == 0 else self.payoffs[(other, mine)][1]

    def best_responses(self, player, other_action):
        acts = self.actions[player]
        best = max(self._pay(player, a, other_action) for a in acts)
        return [a for a in acts if self._pay(player, a, other_action) == best]

    def dominant_action(self, player):
        """Action strictement dominante (meilleure reponse unique contre TOUT), sinon None."""
        for a in self.actions[player]:
            if all(self.best_responses(player, o) == [a] for o in self.actions[1 - player]):
                return a
        return None

    def is_nash(self, a, b):
        return a in self.best_responses(0, b) and b in self.best_responses(1, a)

    def pure_nash(self):
        return [(a, b) for a in self.actions[0] for b in self.actions[1] if self.is_nash(a, b)]

    def pareto_optimal(self, a, b):
        pa, pb = self.payoff(a, b)
        for qa, qb in self.payoffs.values():
            if qa >= pa and qb >= pb and (qa > pa or qb > pb):
                return False
        return True

    # ---------- ajouts : jeux a somme nulle et strategies mixtes ----------
    def is_zero_sum(self):
        return all(a + b == 0 for a, b in self.payoffs.values())

    def mixed_nash(self):
        """Equilibre en strategies mixtes d'un jeu 2x2 : (P(ligne joue action 0), P(colonne joue action 0)), sinon None."""
        (r0, r1), (c0, c1) = self.actions
        A = lambda r, c: self.payoffs[(r, c)][0]
        B = lambda r, c: self.payoffs[(r, c)][1]
        dp = B(r0, c0) - B(r1, c0) - B(r0, c1) + B(r1, c1)
        dq = A(r0, c0) - A(r0, c1) - A(r1, c0) + A(r1, c1)
        if dp == 0 or dq == 0:
            return None
        p = (B(r1, c1) - B(r1, c0)) / dp
        q = (A(r1, c1) - A(r0, c1)) / dq
        return (p, q) if 0 < p < 1 and 0 < q < 1 else None


def bayes_update(prior, likelihood_ratios):
    """Mise a jour de Bayes en cotes : renvoie P(hypothese | indices)."""
    odds = prior / (1.0 - prior)
    for lr in likelihood_ratios:
        odds *= lr
    return odds / (1.0 + odds)
