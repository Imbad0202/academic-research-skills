# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md)

ARS adalah rangkaian lima skill Claude Code yang membantu Anda meneliti, menulis, menelaah, dan merevisi artikel ilmiah.

> **AI adalah kopilot Anda, bukan pilotnya.** AI mengerjakan bagian yang menyita tenaga: mencari referensi, memformat sitasi, dan memeriksa kesesuaian antara angka dan argumen. Anda yang merumuskan pertanyaan, memilih metode, dan menentukan isi di balik kalimat "saya berargumen bahwa".

- **Anda yang memutuskan.** Alur kerjanya dirancang untuk berhenti di setiap tahap dan menunggu konfirmasi Anda. Anda memilih pertanyaan dan metode, menafsirkan hasil, serta bertanggung jawab atas setiap klaim yang Anda ajukan.
- **AI memeriksa pekerjaannya sendiri.** Satu proses penuh mencakup dua pemeriksaan integritas, yaitu sebelum penelaahan dan sebelum versi akhir, dan aturannya tidak mengizinkan satu pun dilewati. Jika salah satunya tidak lolos, Anda yang menentukan tindak lanjutnya, dan keputusan Anda dicatat.
- **AI menguji balik argumen Anda.** Peran Devil's Advocate menyerang argumen Anda dan diarahkan agar tidak mengalah tanpa bukti. Setelah Anda melakukan revisi, penelaahan ulang memeriksa setiap catatan penelaah dan mengecek apakah perubahan yang Anda jelaskan benar-benar ada di dalam naskah.
- **AI menyatakan apa yang tidak dapat diperiksanya.** Baca [Hal yang tidak dapat dipastikan ARS](#hal-yang-tidak-dapat-dipastikan-ars) sebelum Anda mengandalkan hasil apa pun.

ARS tidak membantu Anda menyembunyikan penggunaan AI. ARS dapat mempelajari gaya tulis Anda dari contoh yang Anda berikan, menandai kalimat yang terasa seperti buatan mesin, dan menyusun draf pernyataan penggunaan AI sesuai kebijakan jurnal atau konferensi tujuan Anda. [Mengapa ARS bekerja dengan cara ini](docs/DESIGN_RATIONALE.md) (dalam bahasa Inggris) membahas dasar riset di balik pilihan tersebut.

## Instalasi

Buka Claude Code (CLI, VS Code, atau JetBrains) lalu ketik dua perintah berikut:

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

Setelah itu, jalankan `/ars-plan` dan jelaskan artikel yang sedang Anda kerjakan. ARS akan memulai dialog terpandu dan membantu Anda memetakan struktur bab.

Anda memerlukan versi [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) yang relatif baru, sudah terpasang, dan sudah masuk ke akun Anda. Itu sudah cukup untuk menghasilkan keluaran Markdown. Komponen lainnya bersifat opsional: Pandoc untuk berkas Word, mesin LaTeX seperti tectonic beserta fonnya untuk PDF, serta Python untuk mode revisi, penyaringan di luar mode cepat, beberapa pemeriksaan otomatis (seperti mencari referensi yang disarankan penelaah), beberapa perintah tambahan, dan pengaman yang membatasi berkas mana saja yang boleh ditulis sebagian agen. [Panduan pemasangan](docs/SETUP.md) (dalam bahasa Inggris) menjelaskan semua hal ini beserta cara pemasangan lainnya.

| Tempat Anda bekerja | Langkah yang perlu dilakukan |
|---|---|
| claude.ai atau Claude Desktop (paket berbayar) | Tambahkan repositori ini sebagai marketplace plugin, lalu pasang `academic-research-skills` dari sana ([langkah-langkah](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)). Di obrolan biasa, skill tetap berjalan, tetapi pengaman otomatis (hook) dan agen plugin tidak aktif. |
| Codex CLI | Pasang [edisi Codex](https://github.com/Imbad0202/academic-research-skills-codex). |
| Pi | Pasang [wrapper Pi](pi/README.md) yang dikelola komunitas, dan baca batasannya terlebih dahulu. |
| DeepSeek Harness dan platform lain | Lihat [THIRD_PARTY.md](THIRD_PARTY.md). Pengelola tidak merekomendasikan portingan ini dan tidak mengaudit kodenya. Portingan DeepSeek tidak menyertakan pengaman otomatis. |
| Aplikasi mandiri Claude Science | Aplikasi ini telah ditutup, kecuali untuk Enterprise (8 Januari 2027). [Metode 5](docs/SETUP.md#method-5-claude-science-import-v3140) menjelaskan cara memindahkan skill yang pernah Anda impor di sana. ARS belum menguji proses pemindahan ini maupun apakah skill tersebut berjalan di Claude Science di dalam Claude. |

## Isi paket

Anda dapat memakai satu skill saja atau menjalankan seluruh alur kerja. Sampaikan kebutuhan Anda dengan bahasa sehari-hari, lalu ARS akan memilih skill dan mode yang sesuai, atau bertanya jika permintaan Anda belum jelas. Jika skill yang berjalan tidak sesuai, gunakan perintah langsung seperti `/ars-reviewer` atau `/ars-revision`.

| Skill | Fungsi | Contoh permintaan |
|---|---|---|
| **Deep Research** v2.12.1 | Mencari dan memeriksa sumber, serta membantu Anda merumuskan pertanyaan riset. 8 mode, termasuk tinjauan pustaka, tinjauan sistematis, dan pemeriksaan fakta. | "Bantu saya menyusun riset tentang X" atau "Evaluasi sumber ini sebelum dikutip" |
| **Academic Paper** v3.3.1 | Merencanakan, menyusun draf, dan merevisi artikel, memeriksa sitasi, serta mengonversi format. 11 mode. | "Pandu saya menulis artikel" atau "Revisi draf saya berdasarkan komentar penelaah ini" |
| **Academic Paper Reviewer** v1.11.1 | Menyimulasikan telaah sejawat (Journal-Fit Reviewer + 3 penelaah dinamis + Devil's Advocate). 6 mode. | "Telaah artikel ini" |
| **SR-Screener** v1.0.0 | Menyaring hasil pencarian berdasarkan kriteria kelayakan Anda. Dalam penyaringan penuh, dua penelaah AI menilai setiap entri secara terpisah. Jika satu memilih mempertahankan dan yang lain mengeksklusi, penelaah ketiga mengambil keputusan secara default. Mode cepat memakai satu penelaah. 8 mode. | "Ubah proposal saya menjadi protokol penyaringan" |
| **Academic Pipeline** v3.24.7 | Menjalankan seluruh alur di bawah ini dan meminta konfirmasi Anda di setiap tahap. | "Saya ingin menulis artikel riset lengkap" |

```text
Riset → Penulisan → Pemeriksaan integritas → Penelaahan → Revisi → Penelaahan ulang → Revisi ulang → Pemeriksaan integritas akhir → Finalisasi → Ringkasan proses
```

Tahap revisi bergantung pada hasil penelaahan, dan ringkasan proses bersifat opsional.

Academic Paper dapat menyusun draf dalam bahasa Tionghoa Tradisional, bahasa Inggris, atau keduanya, dan menulis abstrak dalam kedua bahasa tersebut kecuali Anda memilih salah satu. Mode Socratic pada Deep Research dan mode perencanaan pada Academic Paper juga menerima bahasa lain. Jika permintaan dalam bahasa Anda tidak memicu skill, gunakan perintah langsung atau sebutkan nama skill yang dimaksud. ARS mendukung gaya sitasi APA 7 (default), Chicago, MLA, IEEE, dan Vancouver, serta menghasilkan keluaran Markdown, DOCX (melalui Pandoc bila tersedia), LaTeX, dan PDF. [Panduan penggunaan ARS](docs/USAGE.md) menunjukkan cara memberi instruksi untuk setiap mode.

Satu proses penuh untuk artikel sepanjang 15.000 kata diperkirakan memerlukan biaya US$2,80 hingga US$7 berdasarkan tarif daftar Desember 2026, tergantung pada model yang digunakan dan sebelum diskon cache. Biaya yang Anda keluarkan bisa lebih tinggi. [Kinerja dan biaya](docs/PERFORMANCE.md) memuat rincian dan pengaturan yang disarankan.

ARS tidak pernah menjalankan eksperimen. Jika artikel Anda memerlukannya, hentikan sementara alur setelah tahap riset, jalankan eksperimen dengan [Experiment Agent](https://github.com/Imbad0202/experiment-agent) pendamping atau secara mandiri, lalu bawa kembali hasil dan catatannya sebelum Anda mulai menulis ([caranya](docs/USAGE.md#companion-experiment-agent)). ARS memeriksa klaim Anda berdasarkan hasil yang Anda laporkan, bukan eksperimennya sendiri.

## Hal yang tidak dapat dipastikan ARS

ARS memeriksa naskah dan proses yang Anda laporkan: apakah sitasi benar-benar ada, apakah sumber mendukung klaim, dan apakah metode, hasil, gambar, serta tabel yang dilaporkan saling konsisten. Sebagian pemeriksaan memakai sampel atau penilaian AI. Audit yang lebih menyeluruh, yang menilai klaim terhadap sumber rujukannya (secara default berupa sampel jika sitasi melebihi 100), nonaktif secara default, dan penilai AI-nya belum dikalibrasi. Saat fitur ini aktif, klaim yang dinilai tidak memiliki dukungan sumber akan menahan pembuatan berkas akhir. Untuk mengaktifkannya, atur `ARS_CLAIM_AUDIT=1` seperti yang ditunjukkan dalam [panduan pemasangan](docs/SETUP.md#optional-environment-flags-v351).

- **ARS tidak membuktikan bahwa riset benar-benar dilakukan.** ARS **tidak** memastikan bahwa prosedur sungguh-sungguh dijalankan, bahwa data mentah asli, atau bahwa hasilnya dapat direproduksi. Rekayasa yang dilaporkan secara konsisten tetap dapat lolos. Lihat [batasan selengkapnya](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary).
- **Telaahnya bisa keliru.** Penelaah AI dapat salah membaca naskah Anda, mudah mengalah, atau memiliki titik buta yang sama dengan penulis. Dalam penelaahan penuh, ARS memeriksa apakah sumber yang disarankan oleh dua di antara para penelaah benar-benar ada, lalu pemeriksaan AI membandingkan kelemahan yang dilaporkan dengan isi naskah Anda. Pemeriksaan ini tidak menilai apakah sumber yang disarankan relevan, dan akurasi kedua pemeriksaan tersebut belum terukur. Pastikan kebenaran setiap komentar sebelum Anda menindaklanjutinya. Penelaahan langsung saat ini masih berstatus `NOT_CALIBRATED`. Jangan menganggapnya sebagai prediksi keputusan jurnal.
- **Aturannya adalah instruksi, bukan jaminan.** Sebagian besar aturan berupa prompt yang diikuti AI, dan efektivitas banyak aturan tersebut belum terukur.
- **Keputusan penyaringan hanya bersifat pendukung.** Tim penelaah Anda tetap harus memverifikasinya sebelum Anda melaporkan angkanya.

ARS berjalan di atas Claude dan mencari sitasi pada basis data ilmiah publik. Pemeriksaan menggunakan model dari perusahaan lain bersifat opsional dan hanya berjalan setelah Anda mengaturnya serta memberikan persetujuan. [Alur data](docs/DATA_FLOWS.md) menjelaskan data apa yang dikirim dan disimpan oleh skrip ARS sendiri beserta cara menonaktifkannya. [Daftar risiko](docs/RISK_REGISTER.md) memuat risiko yang telah diketahui, dan [Ketersediaan kontrol](docs/CONTROL_AVAILABILITY.md) menunjukkan pengaman mana yang aktif pada instalasi Anda.

## Contoh keluaran

[Lihat berkas dari satu proses nyata](examples/showcase/), termasuk [artikel akhir](examples/showcase/full_paper_apa7.pdf), laporan penelaahan, dan laporan integritas.

Proses ini dijalankan pada Maret 2026 menggunakan versi awal, sehingga tidak mencerminkan kinerja saat ini. Contoh ini juga memperlihatkan batasannya. Setelah tiga putaran pemeriksaan integritas, [audit terpisah](examples/showcase/post_publication_audit_2026-03-09.pdf) masih menemukan masalah pada 21 dari 68 referensi akhir. Pemeriksaan versi saat ini belum diukur pada artikel tersebut.

Artikel itu mencantumkan Claude (Anthropic) sebagai penulis karena peneliti memintanya dalam eksperimen tersebut. Itu bukan publikasi Anthropic, dan ARS tidak mengklaim kepenulisan.

## Dokumentasi lainnya

- **Cara kerja:** [arsitektur](docs/ARCHITECTURE.md), [semua mode](MODE_REGISTRY.md), serta [ruang lingkup dan posisi](POSITIONING.md)
- **Bacaan terpandu:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios) (dalam bahasa Inggris), panduan menyeluruh, tersedia juga [dalam bahasa Tionghoa](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **Tentang proyek:** [tata kelola](GOVERNANCE.md), [keamanan](SECURITY.md), dan [kontribusi](CONTRIBUTING.md)

## Catatan Perubahan

Tiga rilis terbaru. Riwayat lengkapnya ada di [CHANGELOG.md](CHANGELOG.md).

### v3.24.7 (2026-12-22)

**Jika Anda memakai fitur yang memerlukan Python, perbarui PyYAML sendiri.** Versi sebelum 6.0.5 memiliki celah keamanan (CVE-2026-142207). Memperbarui ARS tidak ikut memperbarui PyYAML, dan skripnya tidak memberi peringatan jika versi Anda sudah lama. Di terminal, jalankan `python3 -m pip install --upgrade "PyYAML>=6.0.5"`, yang memerlukan Python 3.10 atau lebih baru. Rilis ini juga memperbaiki pemeriksaan sitasi untuk beberapa gaya sitasi serta membenahi impor dari Zotero, Obsidian, dan Covidence. Sebagian kunci sitasi bisa berubah saat Anda mengimpor ulang, jadi periksa kembali draf yang merujuknya.

### v3.24.6 (2026-12-13)

Menambahkan pemeriksaan penarikan artikel (retraction) opsional untuk daftar DOI yang Anda berikan. Pemeriksaan ini mengirimkan DOI tersebut ke OpenAlex dan Crossref. Saat penelaahan berlangsung, Anda melihat daftarnya terlebih dahulu lalu memutuskan apakah pemeriksaan perlu dijalankan. Pada saat rilis, fitur ini baru diuji dengan data buatan, belum melalui pencarian langsung. Model Google yang disarankan untuk pemeriksaan lintas-model kini adalah Gemini 4 Neon, karena Google telah menghentikan Gemini 4 Argon. Pilihan ini bersifat sementara dan didasarkan pada biaya serta kecepatan, bukan pada akurasi yang terukur. Jika pengaturan Anda masih menyebut Argon, ARS hanya melakukan pemeriksaan dengan satu model.

### v3.24.5 (2026-11-26)

Mode `full` pada Academic Paper kini memeriksa ulang sitasi jika putaran revisinya sendiri mengubah sitasi tersebut. Perubahan yang Anda minta lewat obrolan tidak tercakup. Pencarian sumber pertama pada Deep Research kini mensyaratkan, sesuai aturan, judul yang sama selain perbedaan format kecil, serta nama belakang penulis pertama yang sama. Anda juga dapat meminta ARS memeriksa hingga empat premis di balik klaim yang Anda sebutkan. Pemeriksaan premis tidak menilai klaim itu sendiri, yang tetap mendapat pemeriksaan silang terpisah, dan dapat melewatkan premis dari klaim yang kompleks. Baca setiap hasilnya satu per satu, karena ringkasannya bisa menyatakan semua premis yang diperlukan terpenuhi padahal tidak ada satu pun yang memiliki dukungan.

## Kontributor

Dibuat dan dikelola oleh **Cheng-I Wu** (吳政宜). [CONTRIBUTORS.md](CONTRIBUTORS.md) mencantumkan pihak-pihak yang telah menyumbangkan skill, terjemahan, perbaikan, dan gagasan.

## Lisensi

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Anda boleh membagikan dan mengadaptasi ARS untuk penggunaan nonkomersial dengan mencantumkan atribusi berikut:

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
