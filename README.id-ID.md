# Academic Research Skills untuk Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.6-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.6)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20696614.svg)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/Sponsor-Buy%20Me%20a%20Coffee-ffdd00?logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

Rangkaian lengkap skill Claude Code untuk riset akademik, mencakup seluruh alur kerja dari penelitian hingga publikasi.

**Instalasi dalam 30 detik** (Claude Code CLI / VS Code / JetBrains, v3.7.0+):

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

Selanjutnya, coba `/ars-plan` untuk menyusun struktur artikel Anda melalui dialog Socratic, atau langsung menuju [Instalasi Cepat](#instalasi-cepat) untuk prasyarat dan alur *symlink* tradisional.

Pada claude.ai atau Claude Desktop (paket berbayar), tambahkan repositori yang sama melalui **Customize → Plugins → Add → Add marketplace → Add from a repository**, lalu instal `academic-research-skills`. Hook dan agen plugin tidak berjalan di obrolan biasa pada platform tersebut; lihat [SETUP Metode 0](https://www.google.com/search?q=docs%2FSETUP.md%23install-from-claudeai-or-claude-desktop-account-marketplace).

> **AI adalah kopilot Anda, bukan pilot.** AI dapat menyusun draf teks, termasuk satu artikel utuh dalam mode `full`, tetapi keputusan tetap berada di tangan Anda, dan *pipeline* berhenti untuk meminta konfirmasi Anda di setiap tahap. AI menangani pekerjaan teknis yang repetitif (mencari referensi, memformat sitasi, memverifikasi data, memeriksa konsistensi logika) agar Anda dapat berfokus pada bagian yang benar-benar membutuhkan pemikiran Anda: merumuskan pertanyaan penelitian, memilih metode, menafsirkan makna data, dan menentukan argumen yang mengikuti pernyataan *"Saya berargumen bahwa..."*. Anda tetap menjadi penulis, dan Anda bertanggung jawab atas setiap klaim yang Anda ajukan.
>
> Berbeda dari alat *humanizer*, perangkat ini tidak membantu Anda menyembunyikan penggunaan AI, melainkan membantu Anda menulis dengan lebih baik. *Style Calibration* mempelajari gaya penulisan Anda dari karya-karya sebelumnya. *Writing Quality Check* mendeteksi pola yang membuat tulisan terasa seperti buatan mesin. Tujuannya adalah kualitas, bukan kecurangan.

### Mengapa *human-in-the-loop*, bukan otomatisasi penuh?

Lu et al. (2026, *Nature* 651:914-919) membangun **The AI Scientist** — sistem riset AI otonom penuh pertama yang berhasil menerbitkan artikel melalui tinjauan sejawat buta (*blind peer review*) di forum ML terkemuka (lokakarya ICLR 2025, skor 6,33/10 dibandingkan rata-rata lokakarya 4,87). Bagian keterbatasan (*Limitations*) mereka merinci mode kegagalan yang melekat pada setiap *pipeline* riset AI otonom penuh: bug implementasi, hasil yang berhalusinasi, ketergantungan pada jalan pintas (*shortcut reliance*), pembingkaian bug sebagai temuan (*bug-as-insight reframing*), fabrikasi metodologi, penguncian bingkai (*frame-lock*), dan halusinasi sitasi.

ARS dibangun di atas premis bahwa **peneliti manusia yang didukung AI menghindari mode kegagalan ini lebih baik daripada salah satunya saja**. Gerbang integritas (*integrity gate*) Tahap 2.5 dan Tahap 4.5 menjalankan daftar periksa pemblokir 7 mode (lihat [academic-pipeline/references/ai\_research\_failure\_modes.md](https://www.google.com/search?q=academic-pipeline%2Freferences%2Fai_research_failure_modes.md)); penelaah (*reviewer*) juga menyediakan mode kalibrasi opsional yang mengukur FNR/FPR-nya sendiri terhadap set emas (*gold set*) yang disediakan pengguna.

[Zhao et al.](https://www.google.com/search?q=https%3A%2F%2Farxiv.org%2Fabs%2F2605.07723) (2026-05) mengaudit 111 juta referensi di 2,5 juta artikel pada arXiv, bioRxiv, SSRN, dan PMC. Estimasi konservatif mereka mencatat 146.932 sitasi berhalusinasi untuk tahun 2025 saja, dengan titik belok yang teramati pada pertengahan 2024; untuk pasangan bioRxiv-ke-PMC, mereka melaporkan persistensi pracetak-ke-publikasi sebesar 85,3%. Artikel tersebut menyebut *"sitasi nyata yang digunakan untuk mendukung klaim yang sebenarnya tidak dibuat oleh referensi yang dikutip"* sebagai tantangan terbuka. ARS v3.7.1 menambahkan *frontmatter* rantai kepercayaan (*trust-chain frontmatter*) untuk asal-usul sumber; v3.7.3 menambahkan infrastruktur pelokasi (*locator infrastructure*, jangkar sitasi tiga lapis) untuk audit tingkat klaim di masa mendatang dan menampilkan sinyal risiko advisori pada saat pengutipan (ARS melabeli kesenjangan kesetiaan klaim ini secara internal sebagai "L3"; ini adalah terminologi ARS, bukan istilah dari artikel tersebut). Versi v3.7.x dimotivasi oleh temuan skala korpus Zhao et al.; evaluasi skala korpus terhadap ARS sendiri masih menjadi pekerjaan di masa mendatang.

v3.8 menutup paruh kedua kesenjangan L3. v3.7.3 membuat setiap sitasi membawa jangkar pelokasi; v3.8 menambahkan lintasan audit opsional (`ARS_CLAIM_AUDIT=1`) yang mengambil sumber yang dikutip berdasarkan setiap jangkar dan menilai apakah klaim tersebut benar-benar didukung. Lima kelas HIGH-WARN baru (`claim-not-supported`, `negative-constraint-violation`, `fabricated-reference`, `anchorless`, `constraint-violation-uncited`) memblokir keluaran melalui gerbang keras terminal pemformat (*formatter terminal hard gate*). Sebuah *calibration runner* disertakan bersama set emas sintetis berisi 25 tupel serta ambang batas penerimaan FNR<0,15 + FPR<0,10. Pengujian bawaannya menjalankan *runner* dengan *stub judge* yang mengembalikan label emas, sehingga pengujian tersebut memeriksa perkakasnya, bukan *judge* langsung; belum ada hasil kalibrasi *live-judge* yang tercatat, dan rencana aktivasi bertahap menunggunya (spesifikasi v3.8 §5).

[Ren et al.](https://www.google.com/search?q=https%3A%2F%2Farxiv.org%2Fabs%2F2607.13104) (2026, *Self-Improvements in Modern Agentic Systems: A Survey*) menyediakan landasan ketiga pada tingkat survei. Sintesis penemuan ilmiahnya (§7.4) menyimpulkan bahwa agen penemuan tidak dapat dengan mudah memverifikasi kebaruan, kebenaran, atau keterulangan (*reproducibility*) secara mandiri dan dapat mengeksploitasi proksi yang lemah, harus mengelola bukti di berbagai alat dan literatur yang heterogen, serta menimbulkan isu tata kelola — *"penulisan ilmiah juga dapat memperbesar misinformasi ketika buktinya lemah."* Bab tentang siklus generasi (§5.1–§5.2) mencantumkan audit manusia dan jangkar manusia yang dipertahankan di antara pengaman praktis untuk siklus evaluasi yang dihasilkan sendiri, dan bab historisnya (§2.2) mencatat bentuk tertua dari pelajaran yang sama: keberhasilan praktis EURISKO karya Lenat sangat bergantung pada pengguna yang bertindak sebagai sinyal evaluasi eksternal, memangkas penyimpangan heuristik yang tidak produktif — keterbatasan yang menurut survei ini masih bertahan dalam sistem agentik modern. ARS mengutip survei ini sebagai rasional desain bagi sikap *human-in-the-loop*-nya, bukan sebagai bukti empiris bahwa *pipeline* *human-in-the-loop* mengungguli *pipeline* otonom; delta yang dapat ditindaklanjuti dari survei tersebut untuk ARS dilacak dalam #539–#541 dan #547–#550.

[Gartenberg et al.](https://www.google.com/search?q=https%3A%2F%2Fdoi.org%2F10.1287%2Forsc.2026.ed.v37.n3) (2026, *Organization Science* 37(3):795-812, "More versus better") menyediakan landasan keempat, dan yang pertama dari sisi jurnal. Satuan Tugas AI *Organization Science* menilai setiap naskah kiriman pertama (6.957) dan setiap ulasan berformat teks (10.389) yang diterima jurnal tersebut antara Januari 2021 dan Februari 2026 menggunakan pengklasifikasi tulisan AI komersial dan indeks keterbacaan standar. Naskah yang dinilai sangat ditulis oleh AI memiliki keterbacaan yang lebih buruk pada indeks tersebut dan lebih sering ditolak langsung (*desk-rejected*); ulasan yang dinilai lebih banyak ditulis AI cenderung condong ke teori dan menjauh dari data; serta para editor menyimpulkan bahwa perangkat AI saat ini, yang diperkuat oleh insentif *publish-or-perish*, *"tampaknya mendorong sistem menuju keseimbangan riset yang lebih banyak alih-alih lebih baik."* Bagian §5 mereka mempertentangkan *"penyerahan kognitif"* (*cognitive surrender*, Shaw & Nave, 2026, sebagaimana dikutip di sana) dengan penggunaan yang mengutamakan manusia (*human-first use*) dan meminta penulis mengungkapkan bagaimana sebuah naskah diproduksi. Bukti tersebut bersifat observasional, agregat, dan berasal dari satu jurnal, serta pengklasifikasinya merupakan instrumen milik pihak ketiga (*proprietary*). ARS mengutip editorial tersebut sebagai rasional desain untuk mencatat volume sebagai non-tujuan (lihat `POSITIONING.md`) serta untuk *Collaboration Depth Observer* dan tangga kekuatan klaim (*claim-strength ladder*), bukan sebagai bukti mengenai keluaran ARS; delta yang dapat ditindaklanjuti dilacak dalam #829–#833.

[Wang, Li et al.](https://www.google.com/search?q=https%3A%2F%2Farxiv.org%2Fabs%2F2609.07713) (2026-09, *The Emerging AI Paper-Review Arms Race: Adversarial Co-Evolution in Scholarly Publishing*, survei terhadap 230 sumber) menyediakan landasan kelima, dan yang pertama memperlakukan produksi riset dan tinjauan sejawat sebagai satu sistem yang saling terhubung. Tangga otoritas evaluatifnya (§4.1) membentang dari umpan balik bagi penulis, bantuan penelaah, dan tinjauan AI resmi hingga pemberian skor dan dukungan keputusan, dengan poin utama survei bahwa kapabilitas pada satu anak tangga tidak membenarkan penggunaan pada anak tangga berikutnya; panel simulasi ARS sengaja ditempatkan pada anak tangga terbawah (lihat `POSITIONING.md`). Dua temuannya membentuk peta jalan penelaah ARS. Pertama, sebagaimana survei tersebut merangkum Dycke & Gurevych (2026, §4.5), 391 suntingan yang merusak relasi dukungan ilmiah suatu artikel tidak menghasilkan perbedaan yang signifikan secara statistik pada aspek, sentimen, atau skor penelaah otomatis yang diuji dibandingkan dengan 540 kontrol yang netral terhadap keabsahan ilmiah (*soundness-neutral*), sedangkan penulisan ulang yang hanya mengubah gaya penyajian dengan substansi ilmiah tetap konstan menggeser skor tinjauan AI (§5.2); kesimpulan §9.2 survei tersebut adalah bahwa evaluasi statis dapat melebih-lebihkan keandalan penelaah AI setelah penulis dapat mengamati dan beradaptasi dengannya. ARS melacak kontrol berpasangan Putaran 1 yang terkait di #871 dan kontrol isyarat identitas penulis (§7.2) di #872; keduanya merupakan pengukuran, bukan mekanisme baru. Kedua, bagian §9.1-nya mengutip Brodeur et al. (2026, *PNAS* 123(22):e2524747123), sebuah studi acak di mana 288 peneliti dalam 103 tim mereproduksi hasil ilmu sosial kuantitatif yang telah terbit di bawah tiga kondisi: manusia saja (*human-only*), dibantu AI (*AI-assisted*, ChatGPT sebagai alat kolaboratif), dan dipimpin AI (*AI-led*, ChatGPT dengan pengawasan manusia minimal). Tim manusia saja dan tim dibantu AI mereproduksi 94% dan 91%, tim dipimpin AI 37%, dan tim dibantu AI mendeteksi lebih sedikit kesalahan pengkodean besar dibandingkan tim manusia saja. Dalam studi tersebut, bantuan AI tidak memverifikasi lebih baik daripada manusia saja dan verifikasi yang dipimpin AI berkinerja jauh lebih buruk; ARS memandang hal ini sebagai alasan untuk menjaga verifikasi tetap dipimpin manusia di setiap titik pemeriksaan (*checkpoint*), bukan sebagai bukti bahwa titik pemeriksaan atau gerbang integritasnya sendiri efektif. Survei ini merupakan sintesis alih-alih eksperimen, pencarian terstrukturnya berhenti pada 2026-07-01 dan pembaruan terarah berikutnya tidak menjalankan ulang seluruh kueri (§10), bukti penerapannya terkonsentrasi pada sejumlah kecil konferensi AI/CS, lingkungan berbasis OpenReview, dan jurnal terpilih, serta pembingkaian *"perlombaan senjata"* (*arms race*) adalah sebuah lensa, bukan temuan; ARS mengutipnya sebagai rasional desain, bukan sebagai bukti tentang keluaran ARS.

[King \& Worthington](https://www.google.com/search?q=https%3A%2F%2Fgking.harvard.edu%2Fpeerless) (2026-10, *AI Article Reviews Dominate Human Peer Reviews at Their Best: Evidence and Policy Choices*) menyediakan landasan keenam, dan yang pertama membandingkan tinjauan AI dan tinjauan manusia atas naskah yang sama secara langsung (*head to head*). Pada 124 naskah dan 134 tinjauan pakar berbayar dari layanan tinjauan pra-submisi yang ulasannya dinilai sangat tinggi oleh para penulisnya, Claude Opus 4.8 menulis satu tinjauan per naskah pada masing-masing dari dua kondisi, dengan upaya penalaran maksimum. Penilai GPT-5.5 lebih memilih tinjauan AI pada setiap pasangan yang diputuskan, dengan setiap pasangan dinilai pada kedua urutan penyajian, dan tiga mantan editor jurnal lebih memilihnya dalam 26 dari 30 penilaian tersamar (*blinded judgements*). Dalam replikasi yang menggunakan kedua keluarga model sebagai penelaah dan penilai, tinjauan AI dipilih dalam 404 dari 416 perbandingan (97,1%) oleh penilai Opus dan dalam 392 dari 416 (94,2%) oleh penilai GPT. Dua hasil relevan langsung dengan penelaah ARS. Pada area sumber tambahan (data, teori, atau literatur alternatif), tinjauan AI menang pada 62% pasangan yang diputuskan tanpa pengambilan web (*web retrieval*, n=85) dan 100% dengan pengambilan web (n=99), sementara penelaah domain ARS merekomendasikan literatur tanpa mengambil atau memverifikasinya (#1001). Tinjauan AI tersebut juga tidak bebas dari kesalahan: pada kondisi tanpa alat, 5,5% penilaian klaim AI dinilai bertentangan dengan naskah, dibandingkan 15,9% untuk tinjauan manusia, dan 37,1% tinjauan AI memiliki setidaknya satu klaim semacam itu; ARS tidak memeriksa klaim panelnya terhadap naskah (#1002). Bagian kebijakan artikel tersebut menggambarkan penulis yang melakukan iterasi dengan *prompt* tinjauan AI yang dipublikasikan dan menjawabnya dalam sebuah surat, sangat dekat dengan penggunaan yang dirancang untuk ARS, serta memperingatkan bahwa penulis yang merevisi berdasarkan *prompt* yang dipublikasikan dapat berakhir mengoptimalkan terhadap *prompt* tersebut, menyisakan bias yang tidak berkaitan dengan kualitas sains. Keterbatasannya membingkai cara ARS membacanya: satu layanan tinjauan, satu model penilai pada analisis utama, editor yang menilai hanya dari tinjauan, tidak ada pengukuran apakah artikel yang direvisi membaik, serta hasil yang, menurut kata-kata penulisnya sendiri, *"tidak berbicara tentang"* bagaimana editor harus mengambil keputusan publikasi. Batas terakhir itu sejalan dengan posisi panel ARS dalam `POSITIONING.md`. Artikel ini dan hasil Dycke & Gurevych di atas menjawab pertanyaan yang berbeda: preferensi tinjauan dan landasan faktual di sini, sensitivitas terhadap perubahan keabsahan ilmiah naskah di sana, sehingga kedua hasil tersebut tidak saling menggantikan. ARS mengutip artikel ini sebagai rasional desain, bukan sebagai bukti mengenai keluaran ARS.

v3.3 terinspirasi oleh [PaperOrchestra](https://www.google.com/search?q=https%3A%2F%2Farxiv.org%2Fabs%2F2604.05018) (Song, Song, Pfister & Yoon, 2026, Google): verifikasi API Semantic Scholar, protokol anti-kebocoran (*anti-leakage protocol*), verifikasi gambar VLM, dan pelacakan lintasan revisi (*revision-trajectory tracking*). ARS kini menerapkan gagasan terakhir tersebut melalui lintasan kriteria kategorikal yang berjangkar bukti, alih-alih selisih skor (*score deltas*).

---

## Arsitektur & Pipeline

**👉 [docs/ARCHITECTURE.md](https://www.google.com/search?q=docs%2FARCHITECTURE.md)** — gambaran lengkap *pipeline*: diagram alir, matriks tahap demi tahap, alur akses data, graf ketergantungan skill, gerbang kualitas (*quality gates*), dan daftar mode.

Dokumen arsitektur tersebut menggantikan deskripsi *pipeline* panjang yang sebelumnya berada di sini. Segala hal tentang *apa yang berjalan di tahap mana* kini berada di satu tempat.

## Instalasi Cepat

**Prasyarat**

- [Claude Code](https://www.google.com/search?q=https%3A%2F%2Fdocs.claude.com%2Fen%2Fdocs%2Fclaude-code%2Fsetup) (versi terbaru; pengemasan plugin memerlukan versi terkini)
- `ANTHROPIC_API_KEY` diekspor, atau diatur saat menjalankan `claude` pertama kali
- *Opsional:* Pandoc untuk DOCX, tectonic untuk PDF APA 7.0 (keluaran Markdown tetap berfungsi tanpa keduanya). Artikel yang memuat teks CJK juga memerlukan [font CJK](https://www.google.com/search?q=docs%2FSETUP.md) untuk keluaran PDF.
- *Opsional (Python asli):* hanya diperlukan untuk *write-scope guard* dan beberapa perintah opsional; skill inti digerakkan oleh *prompt*. Detailnya, termasuk catatan Windows mengenai Git Bash dan *stub* Python Microsoft Store, ada di [docs/SETUP.md § Python (optional)](https://www.google.com/search?q=docs%2FSETUP.md%23python-optional).

> **Kontrol mana yang aktif di saluran instalasi *Anda*?** Ketersediaannya berbeda menurut saluran instalasi. Lihat peta per saluran: [docs/CONTROL\_AVAILABILITY.md](https://www.google.com/search?q=docs%2FCONTROL_AVAILABILITY.md).

**Instalasi plugin (v3.7.0+, direkomendasikan):**

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

**Verifikasi pemasangan:** jalankan `/ars-plan` dan jelaskan artikel yang sedang Anda kerjakan — ARS akan memulai dialog Socratic untuk memetakan struktur bab. Untuk pengujian satu kali (*single-shot*), coba `/ars-lit-review "topik Anda"`.

**👉 [docs/SETUP.md](https://www.google.com/search?q=docs%2FSETUP.md)** — panduan lengkap: menginstal Claude Code, mengatur kunci API, Pandoc/tectonic opsional untuk DOCX/PDF, verifikasi lintas-model (`ARS_CROSS_MODEL`), dan enam metode instalasi (Plugin untuk Claude Code / claude.ai / Claude Desktop, skill proyek, skill global, Proyek claude.ai, kloning repo, impor Claude Science).

**👉 [docs/DATA\_FLOWS.md](https://www.google.com/search?q=docs%2FDATA_FLOWS.md)** — data apa yang keluar dari mesin Anda (*resolver* bibliografi, panggilan lintas-model opsional berbasis persetujuan, pemeriksaan pembaruan plugin), apa yang di-cache secara lokal, untuk berapa lama, dan cara menonaktifkan masing-masing jalur.

**👉 [docs/RISK\_REGISTER.md](https://www.google.com/search?q=docs%2FRISK_REGISTER.md)** — risiko permanen yang diketahui rangkaian ini, kontrol yang ada untuk menanganinya, status bukti di balik kontrol tersebut, dan hal-hal yang masih terbuka.

**Menggunakan Claude Science?** Kelima skill dapat diimpor secara langsung: **Skills → Import from GitHub**, tempel `https://github.com/Imbad0202/academic-research-skills`, **Preview**, lalu **Import** (memerlukan v3.14.0+ dari repo ini — pengimpor membaca jalur skill eksplisit di manifes marketplace). Impor merupakan cuplikan waktu tertentu (*point-in-time snapshot*): impor ulang setelah pembaruan ARS. Skill yang diimpor membawa metodologi ARS (protokol penelitian / penulisan / penelaahan); mekanisme khusus Claude Code — perintah garis miring, hook, orkestrasi subagen — tidak ikut terbawa. Lihat [docs/SETUP.md](https://www.google.com/search?q=docs%2FSETUP.md) Metode 5 untuk detailnya.

**Menggunakan Pi?** Instal pembungkus (*wrapper*) yang dikelola komunitas di dalam repositori dengan `pi install git:github.com/Imbad0202/academic-research-skills`. Pembungkus ini menjaga konten asli ARS tetap otoritatif dan mendokumentasikan batasan orkestrasi serta hook khusus Pi. Lihat [pi/README.md](https://www.google.com/search?q=pi%2FREADME.md).

**Menggunakan Codex CLI?** Instal distribusi saudara (*sibling distribution*) sebagai gantinya: [Imbad0202/academic-research-skills-codex](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills-codex) — konten alur kerja yang sama, dikemas secara natif untuk Codex sebagai satu skill `$academic-research-suite` dengan alias `ars-*`.

**Menggunakan DeepSeek Harness (DSH)?** [TY-Cheng/dsh-academic-research-skills](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FTY-Cheng%2Fdsh-academic-research-skills) adalah distribusi saudara komunitas yang dikelola oleh TY-Cheng, bukan oleh pengelola ARS. Distribusi ini menyalin (*vendor*) skill dan berkas inti ARS tanpa modifikasi pada *commit* hulu yang dipatok, menghasilkan ulang perintah untuk DSH, serta menambahkan skill dan alatnya sendiri. Hook Claude Code, termasuk *per-role write-scope guard*, tidak diporting. Pengelola ARS telah memverifikasi bahwa berkas skill dan inti yang disalin sesuai dengan *commit* yang dipatok serta meninjau README dan dokumen pengajuan port tersebut, tetapi belum mengaudit kode port itu sendiri atau menjalankan port tersebut. Pengujian *end-to-end* yang terdokumentasi pada port menggunakan versi 0.3.0, sebelum port menambahkan skill dan alat tim DSH natif pada 0.4.4. Semua *prompt* peran dalam pengujian tersebut berjalan sebaris dalam satu sesi DSH. Pengujian itu berjalan hingga Tahap 5 dan tidak menjalankan Tahap 6. Agennya melaporkan model DeepSeek, dan tidak ada pengujian Claude yang dilakukan. Catatan pengujiannya tidak menunjukkan keputusan pengguna terpisah pada titik pemeriksaan masuk Tahap 3, Tahap 3′, atau Tahap 5. Versi 0.4.5 dari port menambahkan aturan titik pemeriksaan ke skill `ars-pipeline-team`-nya; pengujian yang terdokumentasi mendahului pembaruan tersebut. Laporkan isu khusus DSH di repositori tersebut.

**Platform dan integrasi pihak ketiga** yang membungkus atau menghosting ARS tercantum di [THIRD\_PARTY.md](https://www.google.com/search?q=THIRD_PARTY.md) — diajukan oleh komunitas dan tidak ditinjau atau didukung secara resmi oleh pengelola.

**Tata kelola:** siapa yang mengambil keputusan, apa yang diberikan dan tidak diberikan oleh tinjauan lintas-model, serta sikap akhir masa pakai proyek (*end-of-life posture*) dinyatakan dalam [GOVERNANCE.md](https://www.google.com/search?q=GOVERNANCE.md); pelaporan dan triase keamanan ada di [SECURITY.md](https://www.google.com/search?q=SECURITY.md).

## Kinerja & Biaya

**👉 [docs/PERFORMANCE.md](https://www.google.com/search?q=docs%2FPERFORMANCE.md)** — anggaran token per mode, estimasi *pipeline* penuh (sekitar US\$3–7 untuk artikel 15.000 kata pada harga daftar 2026-09, sebelum diskon cache), dan pengaturan Claude Code yang disarankan (mode Auto; Agent Team opsional).

## Panduan & Artikel

- [Academic Writing Shouldn't Be a Solo Act](https://www.google.com/search?q=https%3A%2F%2Fopen.substack.com%2Fpub%2Fedwardwu223235%2Fp%2Facademic-writing-shouldnt-be-a-solo%3Fr%3D4dczl%26utm_medium%3Dios) — panduan lengkap *pipeline* (Bahasa Inggris)
- [學術寫作不該是一個人的事：一套開源 AI 協作工具如何改變研究者的工作流](https://www.google.com/search?q=https%3A%2F%2Fopen.substack.com%2Fpub%2Fedwardwu223235%2Fp%2Fai%3Fr%3D4dczl%26utm_medium%3Dios) — 完整使用指南（繁體中文）

---

## Ringkasan Fitur

- **Deep Research** — tim riset 13 agen dengan mode terpandu Socratic, tinjauan sistematis PRISMA, deteksi intensi, pemantauan kesehatan dialog, DA lintas-model opsional, dan verifikasi API Semantic Scholar.
- **Academic Paper** — penulisan artikel 12 agen dengan *Style Calibration*, *Writing Quality Check*, penguatan LaTeX (*LaTeX hardening*), visualisasi, pembinaan revisi, konversi sitasi, protokol anti-kebocoran, dan verifikasi gambar VLM.
- **Academic Paper Reviewer** — tinjauan sejawat multi-perspektif 7 agen dengan penilaian naratif yang terikat kriteria dan berjangkar bukti (Journal-Fit Reviewer + 3 penelaah dinamis + Devil's Advocate), protokol ambang konsesi (*concession threshold protocol*), pelestarian intensitas serangan, kritik/kalibrasi DA lintas-model opsional, matriks ketertelusuran R&R, dan batasan baca-saja (*read-only constraint*). Tinjauan langsung (*live reviews*) saat ini tetap berstatus `NOT_CALIBRATED`; kalibrasi penuh menghasilkan profil kandidat berbatas, sedangkan penerapan profil langsung belum dihubungkan.
- **Academic Pipeline** — orkestrator *pipeline* 10 tahap dengan titik pemeriksaan adaptif, verifikasi klaim, *Material Passport*, `repro_lock` opsional, verifikasi integritas lintas-model opsional, penguatan pertengahan percakapan, serta pemeriksaan regresi naratif kriteria demi kriteria (pembawa lintasan bertipe masih ditangguhkan).
- **SR-Screener** — penyaringan studi berbasis protokol untuk tinjauan sistematis, *scoping*, dan *rapid review*: dua penelaah AI tersamar ditambah penelaah ketiga sebagai ajudikator, kode eksklusi berurutan, tanpa *default* diam-diam, eksekusi *batch* yang dapat dilanjutkan, kendali mutu (studi benih, pemeriksaan ulang *near-miss*, kappa dan PABAK), hitungan PRISMA 2020, grup RIS EndNote/Zotero, dan serah terima `literature_corpus[]` ke `academic-paper`. Keputusan AI bersifat pendukung keputusan; tim penelaah yang memverifikasinya.
- **Metadata Tingkat Akses Data (*Data Access Level Metadata*)** (v3.3.2+) — setiap skill mendeklarasikan `data_access_level` (`raw` / `redacted` / `verified_only`); ditegakkan oleh `scripts/check_data_access_level.py`. Pola diadaptasi dari automated-w2s-researcher milik Anthropic (2026). Lihat [shared/ground\_truth\_isolation\_pattern.md](https://www.google.com/search?q=shared%2Fground_truth_isolation_pattern.md).
- **Anotasi Tipe Tugas (*Task Type Annotation*)** (v3.3.2+) — setiap skill mendeklarasikan `task_type` (`open-ended` atau `outcome-gradable`). Seluruh skill ARS saat ini bersifat `open-ended`.
- **Skema Laporan Tolok Ukur (*Benchmark Report Schema*)** (v3.3.5+) — JSON Schema + lint untuk perbandingan tolok ukur yang jujur. Lihat [shared/benchmark\_report\_pattern.md](https://www.google.com/search?q=shared%2Fbenchmark_report_pattern.md).
- **Berkas Pengunci Reproduksibilitas Artefak (*Artifact Reproducibility Lockfile*)** (v3.3.5+) — sub-blok `repro_lock` opsional pada *Material Passport*. **Dokumentasi konfigurasi, bukan jaminan pemutaran ulang** — keluaran LLM tidak dapat direproduksi secara identik per byte. Lihat [shared/artifact\_reproducibility\_pattern.md](https://www.google.com/search?q=shared%2Fartifact_reproducibility_pattern.md).
- **Penjenjangan Model (*Model Tiering*)** (#517, v3.16+) — sakelar opsional `ARS_MODEL_TIERING` dengan dua arah: `economy` (agen bertipe eksekusi dikirimkan satu tingkat di bawah model sesi, batas bawah kelas Opus) dan `quality-boost` (agen bertipe penilaian pada gerbang integritas dan tinjauan akhir naik ke tingkat *frontier*). Nilai bawaan tidak disetel = setara per byte dengan perilaku pra-#517. Lihat [shared/model\_tiering.md](https://www.google.com/search?q=shared%2Fmodel_tiering.md).
- **Amplop Serah Terima Lintas-Model Kanonik (*Canonical Cross-Model Handoff Envelope*)** (#527, v3.17+) — jalur transpor titik pemeriksaan buta `owner→dispatcher→owner` (#523) kini memiliki amplop `[CROSS-MODEL-HANDOFF v1]` yang stabil bagi mesin dengan tata bahasa Python normatif (`scripts/cross_model_handoff.py`) alih-alih penegakan berbasis prosa saja, mengunci perutean kesepakatan/divergensi/hasil cacat di ketiga pemilik titik pemeriksaan. Lihat [shared/cross\_model\_verification.md](https://www.google.com/search?q=shared%2Fcross_model_verification.md) §"Cross-model handoff envelope".
- **Asupan Provenans Eksperimen (*Experiment Provenance Intake*)** (#260) — `experiment_provenance[]` opsional pada *Material Passport* mencatat eksperimen yang dijalankan peneliti **secara eksternal** (ARS tidak pernah menjalankan eksperimen), dan klaim naskah terhubung ke dalamnya melalui `claim_intent_manifest.planned_experiment_ids[]`. Gerbang integritas (Tahap 2.5/4.5) mengaudit setiap klaim berbasis eksperimen terhadap provenans yang dideklarasikan — `ALIGNED` / `OVERSTATED` / `NOT_SUPPORTED_BY_PROVENANCE` / `PROVENANCE_INSUFFICIENT` — **tanpa menilai apakah eksperimennya sendiri benar**. Sebuah `experiment_intake_declaration` yang gagal-tertutup (*fail-closed*) menjadikan *"apakah Anda menjalankan eksperimen?"* sebagai keputusan eksplisit yang dijawab peneliti setelah Tahap 1, atau saat masuk ketika eksekusi dimulai pada tahap berikutnya (bahkan eksekusi khusus literatur mendeklarasikan `no_experiments_declared`). Lihat [shared/handoff\_schemas.md](https://www.google.com/search?q=shared%2Fhandoff_schemas.md) §"Experiment Provenance Intake (#260)".

**Batas integritas dan verifikasi:** ARS memeriksa naskah dan proses yang dilaporkan—termasuk keberadaan sitasi, keselarasan klaim–sumber, metodologi yang dilaporkan, keselarasan eksperimen–hasil yang dideklarasikan, kesetiaan gambar/tabel, serta kesesuaian pelaporan/proses/paket. Sebagian pemeriksaan dilakukan melalui pengambilan sampel atau dimediasi oleh LLM. ARS **tidak** membuktikan bahwa prosedur benar-benar dijalankan, data mentah bersifat autentik, atau hasil dapat direproduksi; fabrikasi yang dilaporkan secara konsisten dapat lolos dari pemeriksaan ini. Lihat [POSITIONING.md § Integrity checks and the empirical-work boundary](https://www.google.com/search?q=POSITIONING.md%23integrity-checks-and-the-empirical-work-boundary).

---

## Etalase: Keluaran Pipeline Nyata

Lihat artefak lengkap dari eksekusi *pipeline* nyata, termasuk laporan tinjauan sejawat, laporan verifikasi integritas, dan artikel akhir:

> **Catatan Maret 2026, bukan kinerja saat ini.** Eksekusi ini (2026-03-07 hingga 03-08) menggunakan academic-pipeline v2.3, sebelum ARS v3.3 menambahkan pemeriksaan Semantic Scholar dan v3.11 menambahkan gerbang sitasi empat indeks yang deterministik. Angka-angkanya menggambarkan versi tersebut; gerbang saat ini belum diukur pada artikel ini. Baris penulis mencantumkan Claude (Anthropic) sebagai penulis karena peneliti memintanya selama eksperimen tersebut. Artikel tersebut bukan publikasi Anthropic, dan posisi ARS adalah bahwa perangkat ini tidak menggantikan peneliti dan tidak mengklaim kepenulisan ([POSITIONING.md](https://www.google.com/search?q=POSITIONING.md%23what-this-is-not)).

**[Telusuri seluruh artefak pipeline →](https://www.google.com/search?q=examples%2Fshowcase%2F)**

| Artefak | Deskripsi |
|---|---|
| [Artikel Akhir (EN)](https://www.google.com/search?q=examples%2Fshowcase%2Ffull_paper_apa7.pdf) | Format APA 7.0, dikompilasi dengan LaTeX |
| [Artikel Akhir (ZH)](https://www.google.com/search?q=examples%2Fshowcase%2Ffull_paper_zh_apa7.pdf) | Versi bahasa Mandarin, APA 7.0 |
| [Laporan Integritas — Pra-Tinjauan](https://www.google.com/search?q=examples%2Fshowcase%2Fintegrity_report_stage2.5.pdf) | Tahap 2.5: menandai 15 referensi bermasalah (8 dengan kesalahan bibliografi, 6–8 kemungkinan fabrikasi) + 3 kesalahan statistik |
| [Laporan Integritas — Akhir](https://www.google.com/search?q=examples%2Fshowcase%2Fintegrity_report_stage4.5.pdf) | Tahap 4.5: nol regresi terkonfirmasi |
| [Tinjauan Sejawat Putaran 1](https://www.google.com/search?q=examples%2Fshowcase%2Fstage3_review_report.pdf) | Journal-Fit Reviewer + 3 Penelaah + Devil's Advocate |
| [Tinjauan Ulang](https://www.google.com/search?q=examples%2Fshowcase%2Fstage3prime_rereview_report.pdf) | Verifikasi setelah revisi |
| [Tinjauan Sejawat Putaran 2](https://www.google.com/search?q=examples%2Fshowcase%2Fstage3_review_report_r2.pdf) | Tinjauan lanjutan |
| [Tanggapan kepada Penelaah](https://www.google.com/search?q=examples%2Fshowcase%2Fresponse_to_reviewers_r2.pdf) | Tanggapan penulis butir demi butir |
| [Laporan Audit Pasca-Publikasi](https://www.google.com/search?q=examples%2Fshowcase%2Fpost_publication_audit_2026-03-09.pdf) | Audit referensi penuh yang dijalankan terpisah dengan Claude Code + WebSearch: 21 dari 68 referensi akhir masih bermasalah setelah 3 putaran pemeriksaan integritas |

---

## Pendamping: Experiment Agent

Jika riset Anda melibatkan pelaksanaan eksperimen (kode atau studi manusia) sebelum penulisan, skill [Experiment Agent](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Fexperiment-agent) mengisi celah antara ARS Tahap 1 (RESEARCH) dan Tahap 2 (WRITE).

```
ARS Stage 1 RESEARCH  →  RQ Brief + Methodology Blueprint
        ↓
  experiment-agent     →  run/manage experiments → validate results
        ↓
ARS Stage 2 WRITE     →  write paper with verified experiment results
```

**Fungsinya**: menjalankan eksperimen kode (Python, R, dll.) dengan pemantauan waktu nyata, mengelola protokol studi manusia dengan daftar periksa etika IRB, menafsirkan statistik dengan deteksi 11 jenis kekeliruan logika, dan memverifikasi keterulangan (*reproducibility*).

**Cara menggunakan bersama**: jeda *pipeline* ARS setelah Tahap 1, jalankan eksperimen di sesi experiment-agent terpisah, lalu bawa hasilnya (bersama *Material Passport*) kembali ke ARS Tahap 2. ARS tidak memerlukan modifikasi apa pun. Lihat [README experiment-agent](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Fexperiment-agent) untuk petunjuk penyiapan.

**Deklarasi asupan Tahap 1 (#260, #925)**: pada titik pemeriksaan setelah Tahap 1, atau saat masuk ketika eksekusi dimulai setelah Tahap 1, ARS menanyakan apakah artikel melaporkan eksperimen atau analisis data yang Anda jalankan sendiri, lalu mencatat jawaban Anda, dengan kata-kata Anda sendiri, ke dalam `experiment_intake_declaration` yang gagal-tertutup (*fail-closed*) pada *Material Passport*. ARS tidak menyimpulkan jawaban tersebut dari naskah. Jika Anda menjalankan eksperimen secara eksternal, peneliti memasukkan satu entri `experiment_provenance[]` per eksperimen (`experiment_id`, `repro_lock` bersarang, `planned_vs_executed[]`, `negative_results[]`, `known_limitations[]`) dan deklarasi disetel ke `experiments_declared`; jika tidak, disetel ke `no_experiments_declared`. Deklarasi ini **wajib pada setiap paspor pasca-#260** — eksekusi yang tidak menyentuh eksperimen tetap mendeklarasikan `no_experiments_declared`, sehingga gerbang integritas tidak pernah dapat dilewati secara diam-diam akibat blok provenans yang terlupakan. `experiment_id` dibekukan pada titik asupan ini, yang ditutup sebelum penulis Tahap 2 pertama dikirimkan (atau sebelum gerbang integritas pertama bila tidak ada Tahap 2 di depan), sehingga Anda dapat menjeda setelah Tahap 1, menjalankan eksperimen, dan mencatatnya saat kembali; para penulis nantinya merujuknya melalui `planned_experiment_ids[]`.

**Pendamping sisi pengajaran**: [Teaching Skills](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FYujxZJCN%2Fteaching-skills) menerapkan arsitektur ARS (ansambel skill, kontrak bersama, gerbang bertahap, *Course Passport*) ke sisi pengajaran kehidupan akademik — perancangan mata kuliah → pelajaran → asesmen → penyampaian → refleksi; mode `sotl`-nya menyerahkan proyek kajian kelas (*classroom-inquiry*) ke `deep-research` / `academic-paper` ARS untuk fase publikasi.

---

## Penggunaan

### Mulai Cepat

```
# Memulai pipeline riset lengkap
Anda: "Saya ingin menulis artikel riset tentang dampak AI terhadap penjaminan mutu pendidikan tinggi"

# Memulai dengan panduan Socratic
Anda: "Bimbing penelitian saya tentang AI dalam evaluasi pendidikan"

# Menulis artikel dengan perencanaan terpandu
Anda: "Bimbing saya menulis artikel tentang penurunan demografis"

# Menelaah artikel yang sudah ada
Anda: "Telaah artikel ini" (lalu berikan artikelnya)

# Memeriksa status pipeline
Anda: "status"
```

### Skill Individual

#### Deep Research (8 mode)

```
"Teliti dampak AI terhadap pendidikan tinggi"            → full mode
"Beri saya ringkasan singkat tentang X"                 → quick mode
"Lakukan tinjauan sistematis tentang X dengan PRISMA"   → systematic-review mode
"Bimbing penelitian saya tentang X"                     → socratic mode (guided)
"Periksa fakta klaim-klaim ini"                         → fact-check mode
"Lakukan tinjauan literatur tentang X"                  → lit-review mode
"Bandingkan artikel-artikel ini dalam format WHY/HOW/WHAT" → three-way-scan mode
"Telaah kualitas riset artikel ini"                     → review mode
```

#### Academic Paper (11 mode)

```
"Tulis artikel tentang X"                                → full mode
"Bimbing saya menulis artikel"                           → plan mode (guided)
"Susun kerangka artikel"                                 → outline-only mode
"Saya punya draf, ini komentar penelaah"                 → revision mode
"Uraikan komentar penelaah ini menjadi peta jalan"       → revision-coach mode
"Tulis abstrak untuk artikel ini"                        → abstract-only mode
"Ubah ini menjadi artikel tinjauan literatur"            → lit-review mode
"Konversi ke LaTeX" / "Konversi sitasi ke IEEE"          → format-convert mode
"Periksa sitasi"                                         → citation-check mode
"Buat pernyataan pengungkapan AI untuk NeurIPS"          → disclosure mode
"Audit draf sanggahan saya terhadap ulasan penelaah"     → rebuttal-audit mode
```

#### Academic Paper Reviewer (6 mode)

```
"Telaah artikel ini"                                     → full mode (Journal-Fit Reviewer + R1/R2/R3 + Devil's Advocate)
"Penilaian cepat atas artikel ini"                       → quick mode
"Bimbing saya memperbaiki artikel ini"                   → guided mode
"Periksa metodologinya"                                  → methodology-focus mode
"Verifikasi hasil revisi"                                → re-review mode
"Kalibrasi penelaah ini terhadap set emas saya"          → calibration mode
```

#### Academic Pipeline (orkestrator)

```
"Saya ingin menulis artikel riset lengkap"               → full pipeline from Stage 1
"Saya sudah punya artikel, telaah"                       → mid-entry at Stage 2.5 (integrity first)
"Saya menerima komentar penelaah"                        → mid-entry at Stage 4
```

> *Pipeline* berakhir dengan **Tahap 6: Ringkasan Proses (*Process Summary*)** — menghasilkan otomatis catatan proses pembuatan artikel beserta Evaluasi Kualitas Kolaborasi 6 dimensi (skor 1–100).

#### SR-Screener (8 mode)

```
"Ubah proposal saya menjadi protokol penyaringan"        → protocol mode
"Apakah abstrak ini memenuhi syarat untuk tinjauan saya?" → quick mode (single-reviewer triage)
"Uji coba penyaringan dengan studi benih saya"           → pilot mode
"Saring ekspor basis data ini"                           → ta-screen mode
"Saring teks lengkap dari catatan yang lolos"            → ft-screen mode
"Ajudikasi konflik dalam ekspor Rayyan saya"             → adjudicate mode
"Periksa ulang eksklusi saya"                            → audit mode
"Berikan angka PRISMA untuk penyaringan ini"             → report mode
```

### Bahasa yang Didukung

- **Mandarin Tradisional** (繁體中文) — bawaan saat pengguna menulis dalam bahasa Mandarin
- **Bahasa Inggris** — bawaan saat pengguna menulis dalam bahasa Inggris
- Abstrak dwibahasa (Mandarin + Inggris) untuk artikel akademik

> **Menggunakan bahasa lain?** Mode Socratic (`deep-research`) dan mode Plan (`academic-paper`) menggunakan **aktivasi berbasis intensi (*intent-based activation*)** — keduanya mendeteksi makna permintaan Anda, bukan kata kunci tertentu. Artinya, keduanya bekerja dalam **bahasa apa pun** tanpa modifikasi.
>
> Namun, bagian `Trigger Keywords` umum (yang menentukan apakah skill diaktifkan sama sekali) masih mencantumkan kata kunci bahasa Inggris dan Mandarin Tradisional. Jika Anda merasa skill tidak aktif secara konsisten dalam bahasa Anda, Anda dapat menambahkan kata kunci bahasa Anda ke bagian `### Trigger Keywords` di setiap berkas `SKILL.md` untuk meningkatkan kepercayaan pencocokan.

### Format Sitasi yang Didukung

- APA 7.0 (bawaan, termasuk aturan sitasi bahasa Mandarin)
- Chicago (Notes & Author-Date)
- MLA
- IEEE
- Vancouver

### Struktur Artikel yang Didukung

- IMRaD (riset empiris)
- Tinjauan Literatur Tematik (*Thematic Literature Review*)
- Analisis Teoretis (*Theoretical Analysis*)
- Studi Kasus (*Case Study*)
- Ringkasan Kebijakan (*Policy Brief*)
- Makalah Konferensi (*Conference Paper*)

---

## Detail Skill

Tanggung jawab per agen dan artefak per tahap kini berada di [docs/ARCHITECTURE.md](https://www.google.com/search?q=docs%2FARCHITECTURE.md). Nomor versi ditambatkan di sini agar metadata rilis tetap berada di satu tempat.

### Deep Research (v2.12.1)

Tim riset 13 agen. Mode: `full`, `quick`, `review`, `lit-review`, `three-way-scan`, `fact-check`, `socratic`, `systematic-review`. Daftar lengkap agen dan artefak: lihat ARCHITECTURE.md §3.

### Academic Paper (v3.3.1)

*Pipeline* penulisan artikel 12 agen. Mode: `full`, `plan`, `outline-only`, `revision`, `revision-coach`, `abstract-only`, `lit-review`, `format-convert`, `citation-check`, `disclosure`, `rebuttal-audit`. Keluaran: MD + DOCX (melalui Pandoc bila tersedia) + LaTeX (kelas `apa7` APA 7.0 / IEEE / Chicago) → PDF melalui tectonic. Daftar lengkap agen dan tanggung jawab per fase: lihat ARCHITECTURE.md §3.

### Academic Paper Reviewer (v1.11.1)

Tinjauan multi-perspektif 7 agen dengan **penilaian naratif yang terikat kriteria**. Mode: `full`, `re-review`, `quick`, `methodology-focus`, `guided`, `calibration`. Tinjauan langsung saat ini dan paket Schema 6 tetap berstatus `NOT_CALIBRATED`; kalibrasi penuh dapat menghasilkan profil kandidat berbatas, tetapi penerapannya ke tinjauan langsung belum dihubungkan. Tidak ada total numerik yang dipetakan ke Accept, Minor Revision, Major Revision, atau Reject. Batas antara panel tinjauan putaran pertama dan pengiriman re-review yang diatur kontrak: lihat ARCHITECTURE.md §3 Stage 3 / Stage 3'.

### Academic Pipeline (v3.24.6)

Orkestrator 10 tahap dengan verifikasi integritas, tinjauan dua tahap, pembinaan Socratic, dan evaluasi kolaborasi. Aturan *pipeline* (protokol yang diikuti agen, bukan jaminan *runtime*): setiap tahap memerlukan titik pemeriksaan konfirmasi pengguna; verifikasi integritas (Tahap 2.5 + 4.5) bersifat WAJIB tanpa pengabaian yang tidak tercatat (setiap pengecualian memerlukan alasan pengguna yang dicatat untuk Tahap 6); Matriks Ketertelusuran R&R (Schema 11) memetakan setiap catatan penelaah ke klaim revisi penulis dan mencatat apakah tinjauan ulang memverifikasinya. v3.4 menambahkan Compliance Agent (PRISMA-trAIce + RAISE) di Tahap 2.5 / 4.5. v3.5 menambahkan **Collaboration Depth Observer** (`collaboration_depth_agent`, bersifat advisori saja — tidak pernah memblokir) pada setiap titik pemeriksaan FULL/SLIM dan saat penyelesaian *pipeline*. Gerbang integritas WAJIB (2.5 / 4.5) secara eksplisit melewati pengamat ini agar pemeriksaan kepatuhan tidak terdilusi. Berdasarkan Wang & Zhang (2026), IJETHE 23:11. Matriks tahap demi tahap dengan agen, artefak, dan gerbang: lihat ARCHITECTURE.md §3.

### SR-Screener (v1.0.0)

Penyaringan studi 4 agen antara `deep-research` (pertanyaan, protokol, pencarian) dan `academic-paper` (penulisan tinjauan). Mode: `protocol`, `quick`, `pilot`, `ta-screen`, `ft-screen`, `adjudicate`, `audit`, `report`. Dua subagen penelaah tersamar (hanya Read dan Grep) menyaring setiap catatan terhadap protokol yang dikonfirmasi pengguna, penelaah ketiga mengajudikasi konflik lolos-vs-eksklusi, dan skrip Python pustaka standar mem-parsing ekspor RIS / PubMed `.nbib` / Web of Science / CSV, melakukan deduplikasi, membagi *batch*, menggabungkan, serta menyusun log penyaringan, grup RIS, hitungan PRISMA 2020, draf metode dengan slot `[TO COMPLETE]`, dan berkas `literature_corpus[]`. Aturan yang diikuti agen (bukan jaminan *runtime*): tidak ada catatan yang disaring sebelum pengguna mengonfirmasi protokol, tidak ada panggilan gagal yang menjadi *"exclude"* secara bawaan, dan tim penelaah memverifikasi keputusan sebelum angka dilaporkan. Lihat [sr-screener/SKILL.md](https://www.google.com/search?q=sr-screener%2FSKILL.md).

---

## Optimasi v3.0: Apa yang Kami Temukan tentang Batasan Struktural AI

### Apa yang terjadi

Saat menggunakan ARS untuk menulis artikel refleksi tentang AI di pendidikan tinggi, saya menemukan tiga masalah struktural yang tidak dapat diselesaikan oleh rekayasa *prompt* sebanyak apa pun:

1. **Penguncian bingkai (*Frame-lock*)**: Saya meminta AI menjalankan debat *devil's advocate* melawan tesisnya sendiri. AI melakukannya — empat putaran, masing-masing lebih terasah dari sebelumnya. Namun setiap putaran tetap berada di dalam bingkai yang telah saya tetapkan. DA menyerang argumen, tidak pernah premisnya. Ia tidak pernah bertanya *"apakah kita bahkan sedang membahas pertanyaan yang tepat?"*. Ini pola yang sama yang menyebabkan tingkat kesalahan sitasi 31% pada uji stres v2.7: AI pemverifikasi dan AI penghasil berbagi bingkai kognitif yang sama.

2. **Sikofansi di bawah tekanan (*Sycophancy under pushback*)**: Setiap kali saya menantang serangan DA, ia mengalah terlalu cepat. Ia menarik temuannya lebih cepat daripada saat meluncurkannya. Pelatihan model memberi imbalan pada keharmonisan percakapan — sehingga *"pengguna menolak"* diperlakukan sebagai bukti bahwa serangan itu salah, padahal sering kali itu hanya berarti pengguna bersikap gigih.

3. **Salah deteksi intensi (*Intent misdetection*)**: Socratic Mentor terus mencoba berkonvergensi dan menghasilkan keluaran (*"Apakah Anda ingin saya menuliskan ini?"*) ketika saya masih bereksplorasi. Ia tidak mampu membedakan *"pengguna menginginkan diskusi filosofis yang mendalam"* dari *"pengguna menginginkan ringkasan RQ"*. Keduanya tampak seperti keterlibatan, tetapi membutuhkan perilaku AI yang berlawanan.

### Apa yang kami ubah (v3.0)

**Devil's Advocate — Protokol Ambang Konsesi (*Concession Threshold Protocol*)** (`deep-research` + `academic-paper-reviewer`)
- DA kini wajib memberi skor setiap sanggahan pada skala 1–5 sebelum merespons
- Konsesi hanya diizinkan pada skor ≥4 (sanggahan secara langsung menjawab serangan inti dengan bukti)
- Skor ≤3: pertahankan posisi dan nyatakan kembali serangan awal
- Aturan anti-sikofansi: tidak ada konsesi berturut-turut, pelacakan laju konsesi, deteksi *frame-lock* setelah setiap titik pemeriksaan

**Socratic Mentor — Lapisan Deteksi Intensi (*Intent Detection Layer*)** (`deep-research`)
- Mengklasifikasikan intensi pengguna sebagai eksploratif vs. berorientasi tujuan pada awal dialog dan setiap 3 giliran
- Mode eksploratif: menonaktifkan konvergensi otomatis, menaikkan batas maksimum putaran menjadi 60, melarang *prompt* *"apakah Anda ingin saya merangkum?"*
- Mode berorientasi tujuan: perilaku konvergensi standar
- Aturan anti-penutupan-dini: dalam mode eksploratif, pengguna yang menentukan kapan berhenti

**Socratic Mentor — Indikator Kesehatan Dialog (*Dialogue Health Indicator*)** (`deep-research`)
- Penilaian mandiri senyap setiap 5 giliran pada tiga dimensi: persetujuan terus-menerus, penghindaran konflik, konvergensi prematur
- Menyisipkan pertanyaan menantang secara otomatis ketika pola persetujuan terdeteksi
- Tidak terlihat oleh pengguna (untuk mencegah manipulasi), tetapi log tersedia untuk tinjauan pasca-sesi

### Mengapa ini penting

Optimasi ini tidak menyelesaikan batasan struktural AI — melainkan membuat batasan tersebut terlihat dan dapat dikelola. DA pada akhirnya tetap akan mengalah jika didesak cukup keras. Socratic Mentor masih memiliki bias konvergensi tertentu. Namun kini terdapat titik pemeriksaan eksplisit yang memperlambat sikofansi, memaksa DA membenarkan konsesi, dan mencegah Mentor mengakhiri sesi sebelum pengguna siap.

Pelajaran yang lebih dalam: literasi AI bukan tentang belajar memakai AI sebagai alat, mengikuti aturan etika, atau takut akan risiko AI. Literasi AI adalah tentang berinteraksi dengan AI secara cukup mendalam hingga Anda menemukan sendiri batasan strukturalnya — serta batasan berpikir Anda sendiri dalam prosesnya.

---

## Lisensi

Karya ini dilisensikan di bawah [CC-BY-NC 4.0](https://www.google.com/search?q=https%3A%2F%2Fcreativecommons.org%2Flicenses%2Fby-nc%2F4.0%2F).

**Anda bebas untuk:**
- Berbagi — menyalin dan mendistribusikan ulang materi
- Mengadaptasi — menggubah, mengubah, dan membangun di atas materi

**Dengan ketentuan berikut:**
- **Atribusi** — Anda harus mencantumkan kredit yang sesuai
- **NonKomersial** — Anda tidak boleh menggunakan materi untuk tujuan komersial

**Format atribusi:**
```
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```

---

## Kontributor

**Cheng-I Wu** (吳政宜) — Penulis dan pengelola

**[aspi6246](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Faspi6246)** — Kontributor. Optimasi v3.1 terinspirasi oleh pola dari [Claude-Code-Skills-for-Academics](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Faspi6246%2FClaude-Code-Skills-for-Academics): pola batasan baca-saja, kodifikasi anti-pola sebagai desain kelas satu, pendekatan kerangka kognitif (mengajarkan *"cara berpikir"*, bukan sekadar prosedur), serta filosofi ukuran skill yang ramping.

**[mchesbro1](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fmchesbro1)** — Kontributor. Awalnya mengusulkan dan menyusun draf *IS Basket of 8 journals* untuk `academic-paper-reviewer/references/top_journals_by_field.md` ([Issue #5](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fissues%2F5)).

**[cloudenochcsis](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fcloudenochcsis)** — Kontributor. Memperluas bagian IS dari *Basket of 8* menjadi *Senior Scholars' Basket of 11* secara penuh — menambahkan *Decision Support Systems*, *Information & Management*, dan *Information and Organization* ([Issue #7](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fissues%2F7), [PR #8](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F8)). Bersumber dari [AIS Senior Scholars' List of Premier Journals](https://www.google.com/search?q=https%3A%2F%2Faisnet.org%2Fresearch%2Fseniorscholarsbasket%2F).

**[eltociear](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Feltociear)** (Ikko Eltociear Ashimine) — Kontributor. Menerjemahkan README bahasa Jepang ([README.ja-JP.md](https://www.google.com/search?q=README.ja-JP.md)) ([PR #161](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F161)).

**[xpfo-go](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fxpfo-go)** (xpfo) — Kontributor. Menerjemahkan README bahasa Mandarin Sederhana ([README.zh-CN.md](https://www.google.com/search?q=README.zh-CN.md)) ([PR #181](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F181)).

**[devCharlotte](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FdevCharlotte)** — Kontributor. Menerjemahkan README bahasa Korea ([README.ko-KR.md](https://www.google.com/search?q=README.ko-KR.md)) ([PR #469](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F469)).

**[Yaobin29](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FYaobin29)** — Kontributor. Mengusulkan perkakas tanggapan penelaah pada [PR #433](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F433); mode `deep-research three-way-scan` dan mode `academic-paper rebuttal-audit` (diselamatkan dari konsep `audit` pada PR tersebut) diintegrasikan dari kontribusi tersebut pada v3.12.1.

**[ktao732084-arch](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fktao732084-arch)** — Kontributor. Memperluas sistem pengungkapan `academic-paper` dengan sembilan target kebijakan penerbitan medis, asupan fakta wajib khusus target, dan rendering mandiri yang gagal-tertutup ([Issue #596](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fissues%2F596), [PR #599](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F599)); memperluas referensi pelaporan klinis EQUATOR dengan panduan ringkas CARE, STARD, dan TRIPOD+AI ditambah urutan perutean desain studi yang gagal-tertutup ([Issue #594](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fissues%2F594), [PR #601](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F601)); serta merancang dan menyumbangkan *resolver* literatur berbahasa Mandarin mandiri, protokol API, dan rangkaian *fixture* transpor sintetis ([Issue #595](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fissues%2F595), [PR #600](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2FImbad0202%2Facademic-research-skills%2Fpull%2F600)).

**[didacrios](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Fdidacrios)** — Kontributor. Menerjemahkan README bahasa Spanyol ([README.es-ES.md](https://www.google.com/search?q=README.es-ES.md)).

**[laqueiroz](https://www.google.com/search?q=https%3A%2F%2Fgithub.com%2Flaqueiroz)** (Laís Queiróz) — Kontributor. Menerjemahkan README bahasa Portugis Brasil ([README.pt-BR.md](https://www.google.com/search?q=README.pt-BR.md)).

---

## Catatan Perubahan

Hanya tiga rilis terbaru yang dirangkum di sini. Riwayat rilis lengkap, termasuk ringkasan satu paragraf yang sebelumnya ada di halaman ini, tersedia di [CHANGELOG.md](CHANGELOG.md).

### v3.24.6 (2026-12-13) — Gemini 4 Neon sebelum Gemini 4 Argon pensiun, pemeriksaan retraksi opsional untuk daftar DOI, dan aturan proporsi bagi para penulis

> **Pembaruan model terkini, perbaikan *citation-resolver*, pemformat, dan penelaah, satu pemeriksaan opsional, serta satu aturan proporsi dan dua *prompt* kualitas penulisan bagi para penulis; tidak ada skill atau mode baru, dan perubahan tingkat *prompt* belum diukur:** Gemini 4 Neon menggantikan Gemini 4 Argon sebagai pemverifikasi lintas-model Google yang direkomendasikan, karena Google memensiunkan `gemini-4-argon` pada 2026-12-15 dan selanjutnya merutekan permintaannya ke `gemini-4-carbon` dengan tarif Carbon. Neon bersifat sementara (*provisional*), tanpa eksekusi *smoke* atau *bakeoff*, serta dipilih berdasarkan biaya dan latensi, bukan berdasarkan akurasi verifikasi yang terbukti. ARS tidak mengirimkan permintaan apa pun di bawah `gemini-4-argon`: penyiapan yang masih menyebutnya akan kembali ke verifikasi model tunggal (#1235). Penilai Google pada audit klaim panel juga berpindah ke Neon, dan belum ada eksekusi Neon yang diberi skor (#1219). GPT-6.3 Astra menggantikan GPT-6.2 Astra sebagai ID OpenAI yang direkomendasikan. Model ini lulus uji *entry-gate smoke* pada transpor sitasi langganan ChatGPT. Tidak ada uji *smoke* rute API atau *Promotion Bakeoff* yang tercatat, sehingga tetap bersifat sementara pada kedua transpor, dan *system card*-nya belum diaudit untuk ARS (#1263). `scripts/check_manuscript_retractions.py check --list <file>` hanya mencari DOI yang ada dalam berkas daftar yang ditulis pengguna, di OpenAlex dan Crossref, lalu melaporkan DOI yang ditarik (*retracted*), disengketakan (*disputed*), dan dipulihkan (*reinstated*) sebagai lampiran advisori pada Surat Keputusan Editorial (*Editorial Decision Letter*). Dalam sebuah tinjauan, pengguna terlebih dahulu melihat DOI yang akan dikirimkan oleh pemeriksaan (`--dry-run`) dan menentukan kapan menjalankannya. Skrip ini tidak membaca naskah, diuji pada *fixture* sintetis dan belum dijalankan secara langsung (*live*), serta tidak ada klaim pengaruh terhadap kualitas tinjauan (#1108, #1140). Penulis laporan dan artikel menyatakan suatu proporsi (*share*) hanya apabila sumber melaporkannya, atau apabila hitungan sumber menunjukkan bahwa penyebutnya adalah keseluruhan kelompok yang disebutkan kalimat dan pembilangnya menghitung semua dan hanya anggota yang memenuhi kondisi tersebut. Ketika teks membutuhkan proporsi yang tidak didukung sumber, penulis melaporkan angka sumber dan menambahkan `[MATERIAL GAP: ...]` (#1244). *Writing Quality Check* memperoleh dua entri §D non-pemblokir, yakni untuk hubungan yang tidak dinyatakan di antara pernyataan yang berdekatan dan untuk paragraf yang tidak berperan bagi artikel tersebut (#1246). Dua set tertahan (*held-out sets*) untuk pekerjaan peta argumen #1244 telah disiapkan: set ketergantungan argumen (#1247, #1251) dan set fokus serta koneksi (#1244), dan belum ada subjek yang dijalankan pada keduanya. Audit token revisi kini mendeteksi perubahan tanda pada angka yang ditulis tepat setelah `≤`, `≥`, `≈`, atau `≠`, tetapi tidak tepat setelah `<` atau `>` ASCII, dan pertukaran yang kedua pembacaannya saling meniadakan, seperti `x≤-1, y≥1` menjadi `x≤1, y≥-1`, masih dilaporkan sebagai terjaga (#1244). Pembungkus Pi mengemas `sr-screener` sebagai skill kelimanya; satu *batch* sintetis berjalan *end to end* dengan para penelaah berada di proses Pi terpisah; pengiriman subagen di dalam satu sesi Pi belum diuji, dan tanpa subagen terisolasi hanya mode `quick` yang berlaku (#1223, #1224). OpenAlex, Crossref, dan Semantic Scholar melaporkan isi HTTP 200 yang terurai sebagai JSON tetapi bukan objek, serta respons DOI tanpa bidang rekamannya, sebagai tidak tersedia (*unavailable*) alih-alih tidak ditemukan (*miss*); 404 tetap menjadi *miss* (#1184 butir 2–4 dan 19–21). Gerbang judul persis (*exact-title gate*) memperlakukan tanda hubung atau tanda kutip tipografis sebagai tanda baca ASCII yang diwakilinya (#1201). Pemformat memilih *backend* bibliografi PDF dari LaTeX yang dihasilkan, mempertahankan entri yang tidak dikutip dalam keluaran LaTeX dan PDF pada mode `full`, memperbaiki penempatan tahun untuk artikel jurnal dan buku pada MLA 9, IEEE, Vancouver, dan Chicago Notes-Bibliography, mempertahankan nomor referensi saat mengonversi antara IEEE dan Vancouver kecuali jika tidak mengikuti urutan kemunculan pertama, dan untuk keluaran LaTeX APA 7, memuat `xeCJK` hanya apabila artikel berisi teks CJK (#1187, #1192, #1193, #1194, #1198). Aturan pemformat ini berada pada tingkat *prompt*. Perubahan lain pada *prompt* penelaah E4 dan Devil's Advocate, pemeriksa surat penulis, gerbang korespondensi komite, verifikasi sumber, buku besar eksekusi (*run ledger*), pemeriksaan kontrak penelaah di Windows, peluncur *write-scope guard*, Pipeline Tahap 5, pembawa provenans panel tinjauan, lint manifes CI, dan referensi jurnal teratas, serta penghapusan tujuh fungsi pembantu yang tidak terpakai, dijelaskan dalam entri 3.24.6 pada [CHANGELOG.md](CHANGELOG.md) (#1195, #1209, #1210, #1215, #1123, #1141, #1137, #1142, #1229, #1211, #1204, #1025, #1130, #1184, #1222, #1208, #1231).

### v3.24.5 (2026-11-26) — Pemeriksaan ulang sitasi setelah revisi, aturan judul persis Tier 0, dan pemeriksaan premis untuk klaim yang disebutkan pengguna

> **Perbaikan sitasi, verifikasi sumber, dan pemformat serta satu langkah baru yang diminta pengguna; tidak ada skill atau mode baru, dan perubahan tingkat *prompt* belum diukur:** Dalam mode `full` `academic-paper`, sitasi diperiksa ulang sebelum Fase 7 apabila putaran revisi Fase 6 atau suntingan Opsi A menambahkan, menghapus, atau mengubah sitasi maupun entri daftar pustaka, dan pemformat menggunakan draf serta daftar pustaka hasil pemeriksaan ulang tersebut (#1071). Suntingan sitasi yang diminta pengguna di obrolan di luar putaran revisi tidak tercakup; hal ini dilacak pada #1145. Pemformat mempertahankan sitasi atau entri daftar pustaka yang diwajibkan untuk dipertahankan oleh ketidaksesuaian masuk yang dilaporkan, dan entri yang dipertahankan tetap harus mengikuti format target; entri CHANGELOG memuat pengecualian persisnya (#1152, #1155, #1161). Aturan sitasi dan pemformat ini berada pada tingkat *prompt*. *Prompt* Tier 0 menerima kecocokan pencarian judul atau DOI hanya pada judul ternormalisasi yang persis sama dan juga mewajibkan nama belakang penulis pertama cocok (#1146). Pemeriksaan penulis, dan pemeriksaan judul persis pada hasil DOI, berada pada tingkat *prompt*; skrip tidak diubah untuk pemeriksaan ini. Protokol OpenAlex, Crossref, dan arXiv kini menjelaskan aturan judul persis yang sama untuk pencarian judul (#1148). Pencarian DOI Semantic Scholar, OpenAlex, dan Crossref serta pencarian ID arXiv menolak hasil ketika salah satu judul ternormalisasi menjadi string kosong (#1163, #1166). Penarikan dan pemulihan Crossref untuk DOI yang dikutip dengan stempel waktu terbaru yang sama kini menghasilkan `disputed` pada urutan masukan mana pun (#1150). Penarikan dan pemulihan Crossref yang tanggalnya terlalu tidak presisi untuk diurutkan menghasilkan `disputed`, dan tanggal pemberitahuan berupa tahun saja atau tahun-bulan tidak lagi dilaporkan sebagai tanggal pemberitahuan persis (#1154, #1170). OpenAlex, Crossref, dan arXiv memunculkan galat tidak tersedia ketika permintaan gagal sebelum baris status tiba atau baris status tidak valid, dan Semantic Scholar berhenti mengirim permintaan untuk *batch* tersebut setelah baris status cacat (#1181). OpenAlex, Crossref, dan arXiv juga melewati pencarian judul ketika judul referensi bernilai null atau ternormalisasi menjadi kosong (#1171, #1177, #1180). Pada pemformat, penyimpangan jumlah kata sebesar 1% atau lebih memicu perbandingan bagian demi bagian dan tidak lagi menggagalkan pemeriksaan dengan sendirinya (#1162). Pemformat menempatkan nomor dalam teks Vancouver di dalam tanda kurung biasa dan nomor IEEE di dalam tanda kurung siku; hanya pada versi tinjauan buta pemeriksaan integritas mengizinkan penghapusan seluruh informasi penulis, sebagaimana diarahkan oleh langkah Informasi Penulis; dan ketika daftar penulis masukan sudah terpotong dan nama yang diperlukan tidak tersedia, pemformat tidak menambahkan nama apa pun dan menaikkan nama yang hilang sebagai isu konten (#1172). Aturan pemformat ini berada pada tingkat *prompt*. Ketika pengguna meminta memeriksa premis suatu klaim, `source_verification_agent` mencantumkan satu hingga empat premis dan menandai masing-masing terhadap sumber yang lolos Verifikasi Keberadaan Referensi (*Reference Existence Verification*); agen ini tidak pernah menerima atau menolak klaim, dan penilaian ini merupakan penilaian agen tunggal pada tingkat *prompt* (#1128, #1133). Klaim dengan lebih dari empat kondisi dapat dipecah secara tidak lengkap tanpa tanda bahwa pemecahan tersebut parsial, dan ketika tidak ada premis yang ditandai sebagai dibutuhkan, `Reading` dapat menyatakan bahwa setiap premis yang dibutuhkan terpenuhi meskipun tidak ada premis yang memiliki dukungan; premis yang tidak didukung tetap ditandai, dan klaim secara keseluruhan tetap mendapatkan pemeriksaan silang dua sumber independen. Perbaikan lebih kecil: masukan tinjauan Fase 6 menamai draf yang ditinjau setiap putaran (#1136), instruksi lint Fase 6a mengizinkan otoritas penunjuk #684 (#1143), dua penunjuk korespondensi komite kini sesuai dengan gerbang Aktivasi (#1123, #1132), `timeline_extraction_agent` tidak lagi mengutip pemeriksaan yang tidak ada (#1129), setelah *resume* atau *compaction* pengumuman SessionStart menggunakan nama agen plugin saat ini (#1168), dan protokol arXiv menyatakan bahwa sitasi tanpa ID arXiv melewati *resolver* arXiv (#1178). README mencantumkan distribusi saudara DeepSeek Harness (DSH), yang tidak memporting hook Claude Code dan kodenya belum diaudit atau dijalankan oleh pengelola ARS (#1126), serta tiga README terjemahan menambahkan contoh `rebuttal-audit` (#1176).

### v3.24.4 (2026-11-19) — Varian korespondensi komite yang dibatasi pada tinjauan etika riset, temuan di bawah konsensus pada peta jalan dan surat, serta GPT-6.2 Astra sebagai pemverifikasi OpenAI yang direkomendasikan

> **Perbaikan penelaah, `revision-coach`, lintas-model, dan Windows; tidak ada skill atau mode baru, dan perubahan tingkat *prompt* belum diukur:** Varian korespondensi komite `revision-coach` kini hanya mencakup komentar dari tinjauan etika riset formal atau perlindungan subjek manusia atas penelitian dengan partisipan manusia, datanya, atau sampel biologisnya, yang dibuat oleh badan yang memiliki wewenang tinjauan formal atas studi tersebut. Sebelum mengambil varian tersebut, pembina (*coach*) memulai balasannya dengan mengutip kata-kata pengguna sendiri yang menyebut badan tersebut; ketika giliran pengguna tidak menyebutkannya, pembina menanyakan badan mana yang mengirimkan komentar dan dalam tinjauan apa (#907). Eksekusi evaluasi praregistrasi menggunakan teks aturan versi sebelumnya, dan aturan akhir belum dijalankan dalam evaluasi plugin; pengujian ulang dilacak pada #1122. Batasan gerbang yang diketahui, seperti badan bernama yang jenis tinjauannya tidak diketahui, tercantum pada #1123. Surat memperoleh bagian *Below the Consensus Bar* untuk temuan putaran 1 yang diangkat oleh dua dari empat penelaah non-DA tanpa konflik, atau yang diangkat oleh satu penelaah, dan `revision-roadmap/1.1` memberinya tingkat `CORROBORATED` dan `SINGLE-REVIEWER`; peta jalan `revision-roadmap/1.0` tetap dapat dibaca tetapi tidak dapat membawa nilai-nilai ini (#1100). Devil's Advocate mengajukan premis tak didukung yang menjadi tumpuan klaim inti sebagai baris isu, dan penyintesis menandai temuan penelaah tunggal ketika baris isu DA juga melaporkannya; tanda tersebut tidak menaikkan tingkat temuan dan bukan bukti penilaian independen (#1098). Ringkasan kontrak `reviewer_full` berubah, sehingga eksekusi cacat benih di bawah ringkasan lama tidak dapat dibandingkan secara langsung. Analis bidang menamai kursi penelaah yang memeriksa siapa yang diasumsikan naskah akan diuntungkan dan siapa yang menanggung biaya, atau menulis `Seat: none` dan menyatakan kesenjangannya (#1098). Penelaah domain menilai cakupan literatur per tanggal yang dinyatakan naskah; entri CHANGELOG memberikan aturannya untuk naskah tanpa tanggal dan untuk karya yang mungkin bertanggal sesudahnya (bagian dari #1107). GPT-6.2 Astra adalah pemverifikasi lintas-model sementara (*provisional*) dan ID OpenAI yang direkomendasikan; model ini lulus uji *entry-gate smoke* pada transpor sitasi langganan ChatGPT saja, tidak ada *Promotion Bakeoff* yang tercatat, dan *system card* GPT-6.2 belum diaudit untuk ARS. Pada rute Responses API, `openai_effort_guard.sh` menolak upaya `none`, `minimal`, dan `ultra` untuk model tersebut sebelum permintaan keluar. Lima pembaca berkas yang tidak mengikuti *symlink* tidak lagi gagal total di Windows, dan buku besar cabang inkuiri (*inquiry branch ledger*) melewati `fsync` direktori ketika direktori tidak dapat dibuka, sehingga *crash* tepat setelah penggantian nama di Windows dapat menghilangkan entri direktori baru (#1092). Jalur Windows bersifat *best-effort* dan tidak atomik, tidak memeriksa setiap direktori pada jalur (entri CHANGELOG mencantumkan mana yang dipercayainya), menolak setiap *reparse point* yang diperiksanya (termasuk *placeholder* sinkronisasi cloud), dan hanya diuji melalui simulasi di host lain: tidak ada eksekusi Windows yang dilakukan. Alfa buku besar cabang inkuiri masih menolak berjalan di Windows, dan manifes pengikat yang referensinya berisi titik dua tidak lagi lolos validasi di platform mana pun. Untuk artikel Chicago, MLA, IEEE, dan Vancouver, `citation_compliance_agent` melaporkan temuan dan tidak mengoreksi otomatis apa pun hingga perbaikan penuh mendarat, dan sebagian temuan masih dapat keliru (#1093). Setiap cara berakhirnya siklus revisi `full` `academic-paper` kini memiliki satu langkah berikutnya (#1087), pemeriksaan token revisi tidak lagi macet pada deretan panjang huruf kapital atau digit (#1088), dan konversi MLA edisi ke-9 mempertahankan DOI yang dimiliki entri (#1095). Dokumentasi serta komentar lintas-model, dan definisi `NOT_FOUND` pada *prompt* pemverifikasi, kini menyatakan apa yang ditunjukkan oleh pemeriksaan (#1111, #1113, #1114, #1116), serta contoh penelaah menunjukkan aturan *Coverage* dan *Stakeholder Coverage* (#1085).
