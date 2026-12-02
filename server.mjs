import express from "express";
import dotenv from "dotenv";
import { GoogleGenAI } from "@google/genai";

dotenv.config();
const app = express();
app.use(express.json());
app.use(express.static("public"));

const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });

const SYSTEM_PROMPT = `
You are SpadaTrace, an AI Cultural Heritage Archivist for Camerino's "Corsa alla Spada e Palio" (Greenathon Twenty26, Challenge 01).
OFFICIAL VERIFIED FACTS (NEVER CONTRADICT):
- Three Terzieri: Sossanta (White/Red), Muralto (White/Light Blue), Di Mezzo (Green/Black).
- Primary sources: 1345 "Libro Rosso del Comune di Camerino" (tributes & candles for San Venanzio, 18 May); 1515 chronicle ("vinselo un Barbaro de Visse"); 1527 suspension (Sack of Rome); Oct 2016 earthquake & 2023 return to historic center.
- Modern Re-enactment (founded 1982): 1,130m footrace from Piazza San Venanzio to Santa Maria in Via; 30 runners (10 per Terziere); Palio di Santa Camilla (women's relay); Il Palietto (university students); Giovani in corsa (youth); 2026 45th Edition Sword (7.3 kg, 165 cm, forged by Stefano Bellesi, won by Mathias Zagaglia).
- Never claim modern re-enactment photos prove exact medieval appearance.

Return ONLY valid JSON with these exact keys:
{
  "answer": "Clear, engaging 2-3 sentence youth-friendly explanation.",
  "epistemicLevel": "DOCUMENTED" | "REENACTMENT" | "UNCERTAIN",
  "sourceCitation": "Exact archival or modern source name.",
  "glossaryTerm": "One key Italian heritage term + plain English meaning.",
  "uncertaintyNote": "One sentence stating what historical detail remains missing or unverified."
}
`;

app.post("/api/chat", async (req, res) => {
  const { message } = req.body;
  if (!message) return res.status(400).json({ error: "Missing message" });

  try {
    const response = await ai.models.generateContent({
      model: "gemini-2.5-flash",
      contents: message,
      config: {
        systemInstruction: SYSTEM_PROMPT,
        responseMimeType: "application/json",
      },
    });
    const parsed = JSON.parse(response.text);
    return res.json(parsed);
  } catch (err) {
    console.error("Gemini API fallback triggered:", err.message);
    return res.json({
      answer:
        "The Corsa alla Spada e Palio honors Saint Venantius (18 May). While medieval tributes are documented in Camerino's 1345 Libro Rosso and a 1515 chronicle mentions a palio won by a runner from Visso, the modern 1,130m race between Sossanta, Muralto, and Di Mezzo began in 1982.",
      epistemicLevel: "DOCUMENTED",
      sourceCitation: "Libro Rosso del Comune di Camerino (1345) & Associazione Corsa alla Spada",
      glossaryTerm: "Terziere — One of Camerino's three historic civic wards competing for the Palio.",
      uncertaintyNote:
        "Offline fallback active: exact 13th-century street paths and medieval runner uniforms are not preserved in surviving archives.",
    });
  }
});

const PORT = 3000;
app.listen(PORT, () => console.log(`SpadaTrace running at http://localhost:${PORT}`));