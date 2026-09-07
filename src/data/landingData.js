import ticketingImg from "../image/ticketing.jpg";
import membershipImg from "../image/membership.jpg";
import scheduleImg from "../image/schedule.jpg";
import merchImg from "../image/merch.png";
import stadiumImg from "../image/stadium.jpg";
import playerImg from "../image/persib-logo2.png"; 
import historyImg from "../image/persib-logo2.png";
import instagramIcon from "../image/instagram3.png";
import linkedinIcon from "../image/linkedin3.png";
import youtubeIcon from "../image/youtube2.png";
import twitterIcon from "../image/X2.png";
import facebookIcon from "../image/facebook2.png";
import appStoreBadge from "../image/app-store.png"; 
import googlePlayBadge from "../image/google-play.png";

export const landingData = {
  navLinks: [
    { label: "Home", href: "#home" },
    { label: "Features", href: "#features" },
    { label: "Review", href: "#review" },
    { label: "FAQ", href: "#faq" },
    { label: "Contact", href: "#contact" },
  ],
  testimonials: [
    {
      name: "Rian Hidayat",
      username: "@rian_bobotoh",
      text: "Gak perlu bingung cari info jadwal pertandingan. Tinggal buka Maung Bot dan pilih informasi yang dibutuhkan. Mantap!"
    },

    {
      name: "Siti Aminah",
      username: "@sitia_persib",
      text: "Pertama kali cari informasi tiket agak bingung, tapi Maung Bot membantu memberikan informasi yang saya butuhkan dengan lebih mudah."
    },

    {
      name: "Budi Santoso",
      username: "@budi_viking",
      text: "Kalau mau cari informasi tentang aturan stadion, tinggal pilih menunya di Maung Bot. Jadi lebih praktis."
    },

    {
      name: "Kang Mus",
      username: "@muslihat_bdg",
      text: "Ngebantu banget buat cari informasi Persib tanpa harus mencari satu-satu. Tinggal pilih menu yang sesuai."
    }
  ],
  useCases: [
    { image: ticketingImg, title: "Ticketing", desc: "Ticket information" },
    { image: membershipImg, title: "MemberSIB", desc: "Membership information" },
    { image: scheduleImg, title: "Match Schedule", desc: "Match information" },
    { image: merchImg, title: "Merchandise", desc: "Product information" },
    { image: stadiumImg, title: "Stadium", desc: "Stadium information" },
    { image: playerImg, title: "Players", desc: "Current players" },
    { image: historyImg, title: "History", desc: "Club achievements" },
  ],
  faqs: [
    {
    question: "Apa itu Maung Bot?",
    answer: "Maung Bot merupakan chatbot Customer Service Persib Bandung yang membantu pengguna memperoleh informasi terkait layanan dan informasi Persib melalui percakapan berbasis menu."
    },
    { 
      question: "Apakah Maung Bot dapat menjawab semua pertanyaan?", 
      answer: "Maung Bot menyediakan informasi sesuai dengan layanan dan alur percakapan yang telah tersedia dalam sistem. Pertanyaan di luar layanan tersebut tidak dapat diproses oleh Maung Bot." 
    },
    { 
      question: "Informasi apa saja yang bisa ditanyakan?", 
      answer: "Informasi yang dapat ditanyakan meliputi jadwal dan hasil pertandingan musiman, tiket dan e-voucher, merchandise persib, keanggotaan memberSIB dan passport Persib, sejarah perjuangan Persib Bandung, hingga tentang stadion GBLA dan Si Jalak Harupat. Jawaban diberikan berdasarkan data informasi yang tersedia dalam sistem Maung Bot." 
    },
    { 
      question: "Seberapa akurat jawaban Maung Bot?", 
      answer: "Jawaban Maung Bot mengikuti informasi dan alur percakapan yang telah ditentukan dalam sistem, sehingga informasi yang diberikan disesuaikan dengan data yang tersedia." 
    },
    { 
      question: "Bagaimana cara menggunakan Maung Bot?", 
      answer: "Login ke akun terlebih dahulu, kemudian pilih menu atau informasi yang ingin diketahui melalui layanan Maung Bot." 
    },
  ],
  footerSocials: [
    { href: "https://www.facebook.com/PERSIB", icon: facebookIcon, label: "Facebook" },
    { href: "https://www.instagram.com/persib/?hl=id", icon: instagramIcon, label: "Instagram" },
    { href: "https://x.com/persib", icon: twitterIcon, label: "X / Twitter" },
    { href: "https://id.linkedin.com/company/persib", icon: linkedinIcon, label: "LinkedIn" },
    { href: "https://www.youtube.com/channel/UCq9VjkTSRBvlyr0sSXwm8Kw", icon: youtubeIcon, label: "YouTube" },
  ],
  footerApps: [
    { href: "https://apps.apple.com/id/app/persib/id1240095475?l=id", icon: appStoreBadge, label: "App Store" }, 
    { href: "https://play.google.com/store/apps/details?id=com.persib.persibpass&hl=id", icon: googlePlayBadge, label: "Google Play" } 
  ],
};