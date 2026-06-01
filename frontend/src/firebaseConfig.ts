// src/firebaseConfig.ts — Updated for minor-project-0000

import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getDatabase } from "firebase/database";

const firebaseConfig = {
  apiKey: "AIzaSyCz0GzF6a8RLj5WXtXhZ6o5qbPhLlmKFKk",
  authDomain: "minor-project-0000.firebaseapp.com",
  databaseURL: "https://minor-project-0000-default-rtdb.asia-southeast1.firebasedatabase.app",
  projectId: "minor-project-0000",
  storageBucket: "minor-project-0000.firebasestorage.app",
  messagingSenderId: "541257307947",
  appId: "1:541257307947:web:2832399d0eae6d0b57d76e",
  measurementId: "G-8SE1RV5MEH"
};

const app = initializeApp(firebaseConfig);

export const auth = getAuth(app);
export const db = getDatabase(app);