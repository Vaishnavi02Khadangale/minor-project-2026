// src/gemini.ts

// Define the shape of the vitals data
interface VitalsData {
  heartRate: number;
  spo2: number;
  temperature: number;
  activity: number;
  weight: number;
  timestamp: number;
}

const API_KEY = process.env.REACT_APP_GEMINI_API_KEY || "AIzaSyAMNRTte_E6ar25pQZMv2wax2zAf3e0uu0";
const API_URL = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${API_KEY}`;

/**
 * Calls the Gemini API to get an AI analysis of the abnormal vitals.
 * @param vitals The abnormal vitals data from the patient.
 * @returns A string containing the AI Nurse Analysis.
 */
export async function getGeminiAnalysis(vitals: VitalsData): Promise<string> {
  if (!API_KEY) {
    return "Error: Gemini API Key is not configured. Please check your .env.local file.";
  }

  // Create a human-readable prompt for the AI
  const systemPrompt = `You are an AI Nurse's Assistant. Your job is to analyze patient vitals, identify the primary concern, and provide a clear, concise summary and recommendations for a caregiver. Do not use markdown. Start directly with the "Overall Assessment:".`;
  
  const userQuery = `Analyze the following patient vitals and provide an "Overall Assessment" and 3-4 bulleted "Recommendations":
- Heart Rate: ${vitals.heartRate.toFixed(1)} bpm
- SpO2: ${vitals.spo2} %
- Temperature: ${vitals.temperature.toFixed(1)} °C
- IV Drip Level (Weight): ${vitals.weight.toFixed(1)} g
- Patient Activity: ${vitals.activity.toFixed(2)} (1.0 is at rest)
`;

  const payload = {
    contents: [{ parts: [{ text: userQuery }] }],
    systemInstruction: {
      parts: [{ text: systemPrompt }]
    },
    generationConfig: {
      temperature: 0.5,
      maxOutputTokens: 2048,
    },
  };

  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      if (response.status === 429) {
          throw new Error(`Rate Limit Reached (429). Google Cloud free tier allows 15 requests per minute. Please wait 60 seconds.`);
      }
      throw new Error(`API Error: ${response.status} ${response.statusText}`);
    }

    const result = await response.json();
    
    if (result.candidates && result.candidates[0].content?.parts?.[0]?.text) {
      return result.candidates[0].content.parts[0].text;
    } else {
      return "Error: Could not parse AI analysis from response.";
    }

  } catch (error: any) {
    console.error("Gemini API call failed:", error);
    return `Error: ${error.message || "Could not connect to AI analysis service."}`;
  }
}