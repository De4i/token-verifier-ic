# GenLayer Builders — Token Verifier IC (submission Projects kedua, minggu 7 Des)

Status: spec siap bangun. Belum dibangun, belum disubmit. Slot mingguan
Builders reset Senin 7 Des 07:00 WIB. Submission Internet Court masih
pending review di dua track (Intelligent Contracts 0-500 BP submission
13d0874f..., Projects 20-4.000 BP submission ca72ab2c...). Spec ini
memakai slot Projects minggu baru dengan aset kedua yang berbeda,
bukan duplikat Internet Court.

## Kenapa aset ini

- Ammora x GenLayer mengumumkan kemitraan token verification (terverifikasi
  3 Des 2026 dari post Ammora @AmmoraHQ di giwa.eco dan newsletter GenLayer
  2 Des): validator GenLayer memeriksa apakah wallet peluncur token dan
  situs/akun sosial resmi proyek dikendalikan tim yang sama, hasilnya
  ditampilkan di samping info token, mulai dari halaman misi testnet Ammora.
- De sedang memposting angle persis ini sebagai Ammora Week 4 post hari ini.
  Demo Token Verifier membuat klaim itu bisa ditunjuk sebagai artefak
  builder, bukan cuma postingan: satu Intelligent Contract yang melakukan
  verifikasi persis seperti yang diumumkan.
- Pola teknisnya sudah terbukti di Internet Court demo (Studio 61999,
  gl.nondet.web.render + gl.nondet.exec_prompt + Equivalence Principle),
  jadi build-nya memakai ulang pola yang sama dengan domain berbeda.

## Desain kontrak (satu file Python, Studio 61999, agent wallet)

Fungsi:
- `request_verification(token_symbol, launching_wallet, evidence_url)`:
  membuka permintaan verifikasi; evidence_url adalah halaman resmi proyek
  (situs atau profil sosial) yang mempublikasikan wallet resminya.
- `resolve_verification(id)`: kontrak mengambil evidence_url
  (gl.nondet.web.render), mengekstrak alamat wallet yang dipublikasikan
  halaman itu, membandingkannya dengan launching_wallet, dan menyimpan
  verdict on-chain beserta rationale:
  - `verified`: halaman resmi mempublikasikan wallet yang sama persis.
  - `mismatch`: halaman resmi mempublikasikan wallet berbeda (sinyal
    peluncuran palsu menyalin nama/sosial proyek).
  - `undetermined`: halaman tidak terjangkau atau tidak mempublikasikan
    wallet apa pun; rationale menjelaskan, bukan gagal diam.
- `get_verification(id)`, `get_verdict(id)`, `verification_count()`.

Penyimpanan: TreeMap[u32, Verification] mengikuti pola Internet Court.
Validators menjalankan ulang fetch + perbandingan di bawah Equivalence
Principle (prompt_comparative pada kategori verdict), jadi hasil tidak
bergantung pada satu fetcher.

## Kasus uji end-to-end (tiga, sama seperti pola Internet Court)

1. Verified: halaman bukti mempublikasikan wallet peluncur yang sama.
2. Mismatch: halaman bukti mempublikasikan wallet berbeda dari peluncur.
3. Undetermined: URL bukti tidak terjangkau.
Halaman bukti untuk kasus 1-2: pakai halaman publik stabil yang
mempublikasikan alamat (mis. halaman GitHub Pages repo demo sendiri yang
mencantumkan wallet resmi demo), supaya kasusnya reproduksibel tanpa
menuduh proyek nyata mana pun. Repo baru terpisah dari internet-court-demo
(Portal menolak URL bukti yang dipakai ulang antar submission).

## Urutan kerja (delegasi De 5-6 Des: yang bisa dikerjakan, kerjakan)

1. Deploy kontrak ke Studio 61999 dengan agent wallet, jalankan 3 kasus,
   simpan transcript + tx hashes.
2. Push repo publik baru (De4i) + halaman bukti GitHub Pages.
3. Tulis draft submission Projects (judul, deskripsi maks karakter form,
   evidence URLs unik), tunjukkan teks persisnya ke De, submit hanya
   sesudah OK De. Nilai track: Projects 20-4.000 BP.
4. Laporkan hasil review begitu keluar; Partner Demo Lab (Mission 101,
   deadline 13 Des) tetap jalur terpisah yang menunggu role builder-wg De,
   draft-nya sudah siap di internet-court-demo/SUBMISSIONS.md bagian B.

## Risiko jujur

- Reviewer bisa menilai ini varian Internet Court; mitigasinya domain dan
  verdict-nya berbeda nyata (verifikasi identitas wallet vs adjudikasi
  sengketa) dan terikat kemitraan partner yang diumumkan. Nyatakan
  batasannya terbuka: satu URL bukti, tanpa staking/appeal.
- Submission Projects pertama (Internet Court) masih pending; submission
  kedua minggu ini memakai slot mingguan baru, bukan menimpa yang pertama.
- Tidak ada klaim partnership di luar yang diumumkan Ammora/GenLayer;
  demo ini implementasi independen dari pola verifikasinya.
