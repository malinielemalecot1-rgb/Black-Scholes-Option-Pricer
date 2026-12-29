import math
import sys

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
except ImportError:
    tk = None


def N(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def n(x):
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def black_scholes(S, K, T, r, sigma):
    if not all(math.isfinite(x) for x in (S, K, T, r, sigma)):
        raise ValueError("Toutes les valeurs doivent être finies.")
    if min(S, K, T, sigma) <= 0:
        raise ValueError("Spot, strike, maturité et volatilité doivent être positifs.")

    d1 = (math.log(S) - math.log(K) + (r + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    discount = math.exp(-r * T)

    call = S * N(d1) - K * discount * N(d2)
    put = K * discount * N(-d2) - S * N(-d1)

    gamma = n(d1) / (S * sigma * math.sqrt(T))
    vega = S * n(d1) * math.sqrt(T) / 100
    theta_base = -S * n(d1) * sigma / (2 * math.sqrt(T))

    return {
        "call": call,
        "put": put,
        "d1": d1,
        "d2": d2,
        "Nd1": N(d1),
        "Nd2": N(d2),
        "delta_call": N(d1),
        "delta_put": N(d1) - 1,
        "gamma": gamma,
        "vega": vega,
        "theta_call": (theta_base - r * K * discount * N(d2)) / 365,
        "theta_put": (theta_base + r * K * discount * N(-d2)) / 365,
        "rho_call": K * T * discount * N(d2) / 100,
        "rho_put": -K * T * discount * N(-d2) / 100,
        "parite": call - put - (S - K * discount),
    }


def volatilite_implicite(S, K, T, r, prix, option):
    if not math.isfinite(prix) or prix < 0:
        raise ValueError("Le prix de marché doit être positif ou nul et fini.")

    if option not in ("call", "put"):
        raise ValueError("Option inconnue.")

    black_scholes(S, K, T, r, 0.2)
    actualise = K * math.exp(-r * T)
    minimum = max(0, S - actualise) if option == "call" else max(0, actualise - S)
    maximum = S if option == "call" else actualise

    tolerance = 1e-10 * max(1, maximum)

    if prix < minimum or prix >= maximum:
        raise ValueError(f"Prix hors bornes : [{minimum:.6f}, {maximum:.6f}[.")
    if prix == minimum:
        return 0.0

    bas, haut = 0.0, 0.5
    while black_scholes(S, K, T, r, haut)[option] < prix:
        haut *= 2
        if haut > 1024:
            raise ValueError("Volatilité implicite hors plage numérique.")

    for _ in range(150):
        milieu = (bas + haut) / 2
        valeur = black_scholes(S, K, T, r, milieu)[option]
        if abs(valeur - prix) <= tolerance:
            return milieu
        if valeur < prix:
            bas = milieu
        else:
            haut = milieu

    return (bas + haut) / 2


def lancer(test=False):
    root = tk.Tk()
    root.title("Black-Scholes Pricer V10")
    root.geometry("1000x720")
    root.minsize(850, 620)

    style = ttk.Style(root)
    style.configure("Title.TLabel", font=("Helvetica", 22, "bold"))
    style.configure("Price.TLabel", font=("Helvetica", 21, "bold"))

    main = ttk.Frame(root, padding=18)
    main.pack(fill="both", expand=True)
    main.columnconfigure(1, weight=1)
    main.rowconfigure(2, weight=1)

    ttk.Label(main, text="Black-Scholes | Option Pricer", style="Title.TLabel").grid(
        row=0, column=0, columnspan=2, sticky="w"
    )
    ttk.Label(main, text="Options européennes sur actions sans dividendes • Prix théoriques").grid(
        row=1, column=0, columnspan=2, sticky="w", pady=(3, 14)
    )

    inputs = ttk.LabelFrame(main, text="Paramètres", padding=14)
    inputs.grid(row=2, column=0, sticky="ns", padx=(0, 14))

    champs = {}
    for i, (nom, valeur) in enumerate([
        ("Spot (€)", "100"),
        ("Strike (€)", "100"),
        ("Maturité (années)", "1"),
        ("Taux sans risque (%)", "3"),
        ("Volatilité (%)", "20"),
        ("Prix de marché (€)", "9.4134"),
    ]):
        ttk.Label(inputs, text=nom).grid(row=i * 2, column=0, sticky="w", pady=(8, 2))
        champ = ttk.Entry(inputs, width=23)
        champ.insert(0, valeur)
        champ.grid(row=i * 2 + 1, column=0, sticky="ew")
        champs[nom] = champ

    option = tk.StringVar(value="call")
    ttk.Label(inputs, text="Option pour la volatilité implicite").grid(row=12, column=0, sticky="w", pady=(14, 3))
    ttk.Combobox(inputs, textvariable=option, values=["call", "put"], state="readonly").grid(row=13, column=0, sticky="ew")

    panneau = ttk.Frame(main)
    panneau.grid(row=2, column=1, sticky="nsew")
    panneau.columnconfigure(0, weight=1)
    panneau.rowconfigure(3, weight=1)

    prix_affiches = tk.StringVar()
    details = tk.StringVar()
    iv_affichee = tk.StringVar(value="Volatilité implicite : —")

    ttk.Label(panneau, textvariable=prix_affiches, style="Price.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
    ttk.Label(panneau, textvariable=details, justify="left", font="TkFixedFont").grid(row=1, column=0, sticky="w")

    choix = tk.StringVar(value="Spot")
    commandes = ttk.Frame(panneau)
    commandes.grid(row=2, column=0, sticky="ew", pady=(14, 5))
    ttk.Label(commandes, text="Sensibilité du prix à :").pack(side="left")
    selecteur = ttk.Combobox(commandes, textvariable=choix,
                             values=["Spot", "Volatilité", "Maturité", "Taux"],
                             state="readonly", width=16)
    selecteur.pack(side="left", padx=8)

    canvas = tk.Canvas(panneau, background="#ffffff", highlightthickness=1,
                       highlightbackground="#d7dee8")
    canvas.grid(row=3, column=0, sticky="nsew")

    ttk.Label(inputs, textvariable=iv_affichee, wraplength=200).grid(
        row=16, column=0, sticky="w", pady=12
    )
    etat = {"parametres": None}

    def lire(nom):
        return float(champs[nom].get().strip().replace(",", "."))

    def tracer():
        p = etat["parametres"]
        if p is None:
            return
        S, K, T, r, sigma = p
        axe = choix.get()
        if axe == "Spot":
            debut, fin, indice, facteur, unite = S * 0.5, S * 1.5, 0, 1, "€"
        elif axe == "Volatilité":
            debut, fin, indice, facteur, unite = sigma * 0.25, sigma * 2, 4, 100, "%"
        elif axe == "Maturité":
            debut, fin, indice, facteur, unite = T * 0.1, T * 2, 2, 1, "an(s)"
        else:
            debut, fin, indice, facteur, unite = r - 0.05, r + 0.05, 3, 100, "%"

        xs = [debut + (fin - debut) * i / 80 for i in range(81)]
        series = {"call": [], "put": []}
        for x in xs:
            parametres = list(p)
            parametres[indice] = x
            resultat = black_scholes(*parametres)
            for cle in series:
                series[cle].append(resultat[cle])

        canvas.delete("all")
        W, H = max(canvas.winfo_width(), 320), max(canvas.winfo_height(), 220)
        gauche, droite, haut, bas = 65, W - 20, 32, H - 48
        ymax = max(max(series["call"]), max(series["put"]), 0.01) * 1.12

        def px(x):
            return gauche + (x - debut) / (fin - debut) * (droite - gauche)

        def py(y):
            return bas - y / ymax * (bas - haut)

        for i in range(5):
            y = ymax * i / 4
            canvas.create_line(gauche, py(y), droite, py(y), fill="#e1e7ef")
            canvas.create_text(gauche - 8, py(y), text=f"{y:.2f}", anchor="e", fill="#43536a")
            x = debut + (fin - debut) * i / 4
            canvas.create_text(px(x), bas + 15, text=f"{x * facteur:.2f}", fill="#43536a")

        canvas.create_line(gauche, haut, gauche, bas, droite, bas, fill="#506078")
        for cle, couleur in [("call", "#087f78"), ("put", "#bf5338")]:
            points = [coord for x, y in zip(xs, series[cle]) for coord in (px(x), py(y))]
            canvas.create_line(*points, fill=couleur, width=2.5)

        canvas.create_text(gauche, 13, text="Prix (€)", anchor="w", fill="#43536a")
        canvas.create_text(droite - 5, 13, text="PUT", anchor="e", fill="#bf5338")
        canvas.create_text(droite - 65, 13, text="CALL", anchor="e", fill="#087f78")
        canvas.create_text((gauche + droite) / 2, H - 10, text=f"{axe} ({unite})", fill="#43536a")

    def calculer():
        try:
            p = (lire("Spot (€)"), lire("Strike (€)"), lire("Maturité (années)"),
                 lire("Taux sans risque (%)") / 100, lire("Volatilité (%)") / 100)
            b = black_scholes(*p)
            etat["parametres"] = p
            prix_affiches.set(f"CALL  {b['call']:.4f} €     PUT  {b['put']:.4f} €")
            details.set(
                f"d1 : {b['d1']:.6f}    d2 : {b['d2']:.6f}\n"
                f"N(d1) : {b['Nd1']:.6f}    N(d2) : {b['Nd2']:.6f}\n\n"
                f"{'Greek':<21}{'CALL':>13}{'PUT':>13}\n"
                f"{'Delta':<21}{b['delta_call']:>13.6f}{b['delta_put']:>13.6f}\n"
                f"{'Gamma':<21}{b['gamma']:>13.6f}{b['gamma']:>13.6f}\n"
                f"{'Vega / 1 pt de vol':<21}{b['vega']:>13.6f}{b['vega']:>13.6f}\n"
                f"{'Theta / jour':<21}{b['theta_call']:>13.6f}{b['theta_put']:>13.6f}\n"
                f"{'Rho / 1 pt de taux':<21}{b['rho_call']:>13.6f}{b['rho_put']:>13.6f}\n\n"
                f"Écart de parité Call-Put : {b['parite']:.3e} €"
            )
            iv_affichee.set("Volatilité implicite : —")
            tracer()
        except (ValueError, ArithmeticError) as erreur:
            messagebox.showerror("Paramètres invalides", str(erreur))

    def calculer_iv():
        try:
            S = lire("Spot (€)")
            K = lire("Strike (€)")
            T = lire("Maturité (années)")
            r = lire("Taux sans risque (%)") / 100
            black_scholes(S, K, T, r, 0.2)
            iv = volatilite_implicite(S, K, T, r, lire("Prix de marché (€)"), option.get())
            iv_affichee.set(f"Volatilité implicite ({option.get()}) : {iv * 100:.4f} %")
        except (ValueError, ArithmeticError) as erreur:
            messagebox.showerror("Volatilité implicite", str(erreur))

    ttk.Button(inputs, text="Calculer prix et Greeks", command=calculer).grid(row=14, column=0, sticky="ew", pady=(20, 5))
    ttk.Button(inputs, text="Calculer volatilité implicite", command=calculer_iv).grid(row=15, column=0, sticky="ew")
    def rafraichir_graphique(event=None):
        try:
            tracer()
        except (ValueError, ArithmeticError):
            canvas.delete("all")
            canvas.create_text(15, 20, anchor="nw", text="Graphique hors plage numérique.")

    selecteur.bind("<<ComboboxSelected>>", rafraichir_graphique)
    canvas.bind("<Configure>", rafraichir_graphique)
    if test:
        root.update_idletasks()
        calculer()
        calculer_iv()
        assert "9.4134" in prix_affiches.get()
        assert "6.4580" in prix_affiches.get()
        assert "20.0000" in iv_affichee.get()
        assert len(canvas.find_all()) > 10
        for axe in ("Volatilité", "Maturité", "Taux"):
            choix.set(axe)
            tracer()
            assert len(canvas.find_all()) > 10
        root.destroy()
        print("Interface : calculs, volatilité implicite et 4 graphiques OK.")
        return
    root.after(100, calculer)
    root.mainloop()


def test_numerique():
    cas = [(100, 100, 1, 0.03, 0.2),
           (80, 100, 0.5, -0.01, 0.3),
           (130, 100, 2, 0.05, 0.4)]

    for p in cas:
        b = black_scholes(*p)
        assert abs(b["parite"]) < 1e-9
        for option in ("call", "put"):
            iv = volatilite_implicite(*p[:4], b[option], option)
            assert abs(iv - p[4]) < 1e-8
            for indice, cle, facteur in [
                (0, "delta_" + option, 1),
                (4, "vega", 100),
                (3, "rho_" + option, 100),
                (2, "theta_" + option, -365),
            ]:
                a = list(p)
                z = list(p)
                h = 0.00001
                a[indice] -= h
                z[indice] += h
                derivee = (black_scholes(*z)[option] - black_scholes(*a)[option]) / (2 * h * facteur)
                assert abs(derivee - b[cle]) < 1e-6
            a = list(p)
            z = list(p)
            h = 0.01
            a[0] -= h
            z[0] += h
            gamma = (black_scholes(*z)[option] - 2 * b[option] + black_scholes(*a)[option]) / h**2
            assert abs(gamma - b["gamma"]) < 1e-6

    b = black_scholes(*cas[0])
    assert abs(b["call"] - 9.41340338) < 1e-7
    assert abs(b["put"] - 6.45795674) < 1e-7

    for p in [(0, 100, 1, 0.03, 0.2), (100, 100, 0, 0.03, 0.2),
              (100, 100, 1, 0.03, 0), (100, 100, 1, 0.03, float("nan"))]:
        try:
            black_scholes(*p)
        except ValueError:
            pass
        else:
            raise AssertionError("Une saisie invalide a été acceptée.")

    print("Tests numériques réussis : prix, Greeks, parité, volatilité implicite et saisies.")
    print(f"Call = {b['call']:.4f} EUR | Put = {b['put']:.4f} EUR")


def demander(message, positif=False, facultatif=False):
    while True:
        texte = input(message).strip().replace(",", ".")
        if facultatif and not texte:
            return None
        try:
            x = float(texte)
            if math.isfinite(x) and (not positif or x > 0):
                return x
        except ValueError:
            pass
        print("Valeur invalide. Recommence.")


def terminal():
    print("\nBLACK-SCHOLES V10 | MODE TERMINAL")
    while True:
        S = demander("Spot (EUR) : ", True)
        K = demander("Strike (EUR) : ", True)
        T = demander("Maturité (années) : ", True)
        r = demander("Taux sans risque (%) : ") / 100
        sigma = demander("Volatilité (%) : ", True) / 100
        try:
            b = black_scholes(S, K, T, r, sigma)
        except (ValueError, ArithmeticError) as e:
            print("Calcul impossible :", e)
            continue

        print(f"\nCALL : {b['call']:.4f} EUR | PUT : {b['put']:.4f} EUR")
        print(f"d1 : {b['d1']:.6f} | d2 : {b['d2']:.6f}")
        print(f"N(d1) : {b['Nd1']:.6f} | N(d2) : {b['Nd2']:.6f}")
        print(f"{'Greek':<21}{'CALL':>13}{'PUT':>13}")
        for titre, c, p in [
            ("Delta", "delta_call", "delta_put"),
            ("Gamma", "gamma", "gamma"),
            ("Vega / 1 pt", "vega", "vega"),
            ("Theta / jour", "theta_call", "theta_put"),
            ("Rho / 1 pt", "rho_call", "rho_put"),
        ]:
            print(f"{titre:<21}{b[c]:>13.6f}{b[p]:>13.6f}")
        print(f"Écart de parité : {b['parite']:.3e} EUR")

        option = input("Volatilité implicite (call/put, Entrée pour ignorer) : ").strip().lower()
        if option:
            try:
                prix = demander("Prix de marché (EUR) : ")
                iv = volatilite_implicite(S, K, T, r, prix, option)
                print(f"Volatilité implicite : {iv * 100:.4f} %")
            except (ValueError, ArithmeticError) as e:
                print("Calcul impossible :", e)

        if input("Nouveau calcul ? (oui/non) : ").strip().lower() != "oui":
            print("Programme terminé.")
            return


def main():
    if "--test" in sys.argv:
        test_numerique()
        return
    if "--terminal" in sys.argv:
        terminal()
        return
    if "--test-gui" in sys.argv:
        lancer(test=True)
        return
    print("Black-Scholes V10 : lancement...", flush=True)
    if tk is None:
        print("Tkinter indisponible : ouverture du mode terminal.")
        terminal()
        return
    try:
        lancer()
    except tk.TclError as e:
        print("Interface graphique indisponible :", e)
        print("Ouverture du mode terminal.")
        terminal()


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nProgramme interrompu.")
