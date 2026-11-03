const express = require('express');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = 3000;

app.use(express.json());

// Route principale
app.get('/', (req, res) => {
    res.json({ message: "Bienvenue sur votre API Open Football filtrable !" });
});

// Route avec logique de filtrage avancée
app.get('/api/:saison/:championnat', (req, res) => {
    const { saison, championnat } = req.params;
    
    // Récupération des filtres de recherche envoyés dans l'URL (?equipe=... ou ?journee=...)
    const filtreEquipe = req.query.equipe;
    const filtreJournee = req.query.journee;
    
    const filePath = path.join(__dirname, 'football.json-master', saison, `${championnat}.json`);

    if (!fs.existsSync(filePath)) {
        return res.status(404).json({ error: "Championnat ou saison introuvable." });
    }

    fs.readFile(filePath, 'utf8', (err, data) => {
        if (err) {
            return res.status(500).json({ error: "Erreur lors de la lecture des données." });
        }

        let donneesFootball = JSON.parse(data);

        // --- APPLICATION DES FILTRES DE RECHERCHE ---

        // 1. Filtrer par Journée / Round
        if (filtreJournee) {
            donneesFootball.rounds = donneesFootball.rounds.filter(round => {
                // On compare le nom de la journée (ex: "Matchday 1" ou "Round 1") avec le chiffre demandé
                return round.name.toLowerCase().includes(filtreJournee.toLowerCase());
            });
        }

        // 2. Filtrer par Équipe
        if (filtreEquipe) {
            donneesFootball.rounds = donneesFootball.rounds.map(round => {
                // Pour chaque journée, on ne garde que les matchs où l'équipe apparaît
                const matchsFiltrés = round.matches.filter(match => {
                    return match.team1.toLowerCase().includes(filtreEquipe.toLowerCase()) || 
                           match.team2.toLowerCase().includes(filtreEquipe.toLowerCase());
                });
                // On met à jour la liste des matchs de cette journée
                return { ...round, matches: matchsFiltrés };
            }).filter(round => round.matches.length > 0); // On supprime les journées vides
        }

        // Envoi des données filtrées bien espacées à l'écran
        res.send(JSON.stringify(donneesFootball, null, 4));
    });
});

app.listen(PORT, () => {
    console.log(`✅ Serveur API intelligent démarré sur http://localhost:${PORT}`);
});
