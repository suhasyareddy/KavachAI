import "./globals.css";
import { LanguageProvider } from "@/context/LanguageContext";
import { AppModeProvider } from "@/context/AppModeContext";
import { LoadingProvider } from "@/context/LoadingContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { VoiceAssistantProvider } from "@/context/VoiceAssistantContext";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import CyberBackdrop from "@/components/CyberBackdrop";
import CyberChatbot from "@/components/CyberChatbot";

export const metadata = {
  title: "KavachAI — Online Scam Scanner & Digital Arrest SOS",
  description:
    "AI-powered scam scanner, Digital Arrest SOS wizard, community threat dashboard, and cyber awareness hub for Bengaluru & India.",
};

const THEME_INIT_SCRIPT = `(function(){try{var s=localStorage.getItem('kavach_theme');var t=(s==='light'||s==='dark')?s:(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');var r=document.documentElement;if(t==='dark'){r.classList.add('dark');}else{r.classList.remove('dark');}r.style.colorScheme=t;}catch(e){}})();`;

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="font-sans antialiased flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100 transition-colors duration-300">
        <ThemeProvider>
          <LanguageProvider>
            <AppModeProvider>
              <LoadingProvider>
                <VoiceAssistantProvider>
                  <CyberBackdrop />
                  <Navbar />
                  <main className="relative z-10 flex-1 pb-6">{children}</main>
                  <Footer />
                  <CyberChatbot />
                </VoiceAssistantProvider>
              </LoadingProvider>
            </AppModeProvider>
          </LanguageProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
