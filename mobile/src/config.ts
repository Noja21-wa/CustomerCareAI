import Constants from 'expo-constants';

// Adresse de ton serveur FastAPI. Par défaut : le PC qui sert l'application Expo (même adresse IP, port 8000).
// Pour la forcer : définir EXPO_PUBLIC_API_URL, par exemple http://192.168.11.146:8000
const FALLBACK = 'http://192.168.11.146:8000';

function guess(): string {
  const hostUri = Constants.expoConfig?.hostUri;
  const host = hostUri ? hostUri.split(':')[0] : undefined;
  return host ? `http://${host}:8000` : FALLBACK;
}

export const API_URL: string = process.env.EXPO_PUBLIC_API_URL ?? guess();