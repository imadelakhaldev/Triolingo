// Firebase configuration
const firebaseConfig = {
  apiKey: "AIzaSyDk1Q5ctw4wnabfKjhMUc9_MPxY5BoMGuM",
  authDomain: "triolingo-2cdd2.firebaseapp.com",
  projectId: "triolingo-2cdd2",
  storageBucket: "triolingo-2cdd2.firebasestorage.app",
  messagingSenderId: "428620989142",
  appId: "1:428620989142:web:e7005c59b371065f4aff77",
  measurementId: "G-V7RPWPFHYH"
};

// Initialize Firebase
firebase.initializeApp(firebaseConfig);

const auth = firebase.auth();
const provider = new firebase.auth.GoogleAuthProvider();

document.getElementById("register-btn").addEventListener("click", async function () {
  const btn = this;

  // Add loading state
  btn.classList.add("btn-loading");

  try {
    // Trigger Google sign-in popup
    const result = await auth.signInWithPopup(provider);

    // Get the ID token
    const token = await result.user.getIdToken();

    // Build the redirect URL: append token to current path
    const currentPath = window.location.pathname; // e.g. "/index.html" or "/index/"
    const redirectUrl = `${window.location.origin}${currentPath}${token}`;

    // Redirect
    window.location.href = redirectUrl;

  } catch (error) {
    // Silently restore button — user cancelled or dismissed the login popup
    // Remove loading state on failure
    btn.classList.remove("btn-loading");
  }
});