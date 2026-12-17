# Les 14 outils de la vidéo « 14 أداة مجانية »

Retrouvés sur GitHub d'après les noms et les étoiles affichés dans la vidéo (lue le 17/12/2026).
Installation sur ton ordinateur : `bash install.sh` (les légers), `bash install.sh --all` (avec les 4 gros studios).

| # | Outil (vidéo) | Dépôt GitHub | Type | Ce qu'il fait | Clé / compte | Poids |
|---|---|---|---|---|---|---|
| 1 | claude-video | bradautomates/claude-video | plugin (skill `/watch`) | Regarde une vidéo YouTube / Reel : images + transcription | facultatif : GEMINI, GROQ ou OPENAI pour la transcription cloud | 1 Mo |
| 2 | Apify MCP | apify/apify-mcp-server | **connecteur** MCP | Récupère profils, Reels, vues, likes d'Instagram, TikTok, YouTube | compte Apify (5 $ gratuits / mois) | distant |
| 3 | YouTube MCP | ZubeidHendricks/youtube-mcp-server | **connecteur** MCP | Stats de chaînes et de vidéos YouTube | `YOUTUBE_API_KEY` (Google Cloud, gratuit) | npm |
| 4 | Anything-to-NotebookLM | joeseesun/qiaomu-anything-to-notebooklm | skill | Envoie des liens / vidéos dans NotebookLM : résumé, podcast | compte Google NotebookLM | 0,5 Mo |
| 5 | YouTube Agent Skill | Jakeschincariol/youtube-agent-skill | plugin, 11 skills | `/yt-script` `/yt-package` `/yt-viral` `/yt-retention` `/yt-shorts` `/yt-seo` `/yt-chapters` `/yt-plan` `/yt-audit` `/yt-edit` `/yt-comment` | aucune | 0,4 Mo |
| 6 | Instagram Agent Skill | Jakeschincariol/instagram-agent-skill | plugin, 13 skills | `/ig-reel` `/ig-caption` `/ig-carousel` `/ig-story` `/ig-viral` `/ig-plan` `/ig-audit` `/ig-dm` … | aucune | 0,6 Mo |
| 7 | Video Shotcraft | Vincentwei1021/video-shotcraft | skill | Pubs produit cinématiques (Remotion, 152 plans) | aucune | 100 Mo |
| 8 | OpenMotion | nexu-io/openmotion | skills (432 styles) | Reproduit le mouvement d'une vidéo de référence en vidéo HTML modifiable | facultatif : `OPENMOTION_TOKEN` | 400 Mo |
| 9 | Stickman Director | doorlessai/stickman-video-director | skill | Script → vidéo stickman avec voix et sous-titres | `GEMINI_API_KEY` ou `APIMART_API_KEY` | 2 Go |
| 10 | Remotion Skills | remotion-dev/skills | 14 skills | Apprend à Claude à faire des vidéos en code React | aucune | 2,5 Mo |
| 11 | FFmpeg Skill | kajisho5/ffmpeg-skill | plugin / skill | Montage local : couper, sous-titres karaoké, recadrer 16:9 → 9:16 | aucune | 120 Mo |
| 12 | Herk Edit Kit | nateherkai/herk-edit-kit | kit (15 skills) | Montage de Reels / Shorts avec HyperFrames, coupe des silences | facultatif : ELEVENLABS, GROQ | 800 Mo |
| 13 | Claude Shorts | AgriciDaniel/claude-shorts | skill `/shorts` | Vidéo longue → Shorts sous-titrés | aucune (GPU NVIDIA conseillé) | 3 Mo |
| 14 | OpenMontage | OpenMontageInc/OpenMontage | studio (141 skills) | Studio de production vidéo complet dans Claude | beaucoup sont facultatives (HeyGen, ElevenLabs, BFL…) | 170 Mo + dépendances |

## Notes

- **Pas sûr à 100 %** pour le n° 13 : la vidéo affiche « Claude Shorts ★812 » ; deux dépôts proches existent, `AgriciDaniel/claude-shorts` (long → court, ce que montre la vidéo) et `fahniazz/claude-shorts-skills` (animation 3D). J'ai pris le premier.
- **Déjà présents** dans tes sessions Claude Code cloud, sous d'autres noms : `youtube-agent`, `watch-video`, `remotion-best-practices`. Vérifie avec `/plugin` avant de doubler.
- **Les connecteurs** (2 et 3) : `install.sh` les ajoute à Claude Code. Pour claude.ai, Apify s'ajoute dans Réglages > Connecteurs > Ajouter un connecteur personnalisé, avec l'URL `https://mcp.apify.com`.
- **Les clés** ne vont jamais dans ce dépôt : mets-les dans ton profil shell (`export YOUTUBE_API_KEY=…`) ou dans le `.env` de l'outil.
- **Sécurité** : ce sont des projets de tiers. J'ai lu le hook de claude-video (il vérifie seulement Python au démarrage) et repéré les clés demandées, mais je n'ai pas audité tout leur code. Les 4 gros studios exécutent `npm install` / `pip install` : à lancer sur ta machine en connaissance de cause.
- **Licences** : toutes ont un fichier LICENSE sauf `remotion-dev/skills`. Remotion est gratuit pour les particuliers et les entreprises de 3 personnes maximum ; au-delà, il faut une licence entreprise.
