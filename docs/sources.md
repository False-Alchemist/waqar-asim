# Source register

[WWA Trading](https://www.wwatrading.com/) links to [@WaqarAsim. on YouTube](https://www.youtube.com/@WaqarAsim.) and [@WaqarAsim10 on X](https://x.com/WaqarAsim10). The six reviewed videos return the same channel ID, `UCAln8cncsISvvLl7NHSABEA`. Collection on 23 December 2026 was selective. No claim of complete channel or account coverage is made.

## Supplied record

*The Public Trade Record*, edition 3.2, November 2026, checked through 19 November. The supplied file is a flattened print. Its buttons and labels are visible, but the file contains no recoverable clickable annotations. Source PDF SHA-256 is `d38150a87f50c7804541d8e91e03ee0bbfd3adb59b68b9eedd8b3f65a4920310`.

| Pages | Data captured | Interpretation |
|---|---|---|
| 8–9 | Rules for inclusion, contribution totals and count checks | Author-defined accounting |
| 13–17 | 105 pair, side, risk and result rows, 12 video labels and 95 MT4 labels | A printed label alone does not establish a working link |
| 20 | Five-stage process | Primary basis for version 1 |
| 21–28 | 19 decision events for four case studies | Reported times, potentially retrospective |
| 37–141 | Chart, record panel, commentary, time and ledger ID per row | PDF page equals row number plus 36 |

[Claims](../data/claims.csv) are a human transcription assisted by OCR across the index, headings and commentary. [Ledger keys](../data/ledger.csv) preserve the printed source identifiers. Counts, result frequency, pair sums and total reconcile to page 9. OCR may still misread individual times. Tags are interpretations of selected commentary, which is sometimes truncated. A missing tag says nothing about whether a condition occurred. Some tags describe subsequent actions. Keep them out of signal input.

Page 8 allows publication up to 30 minutes after entry and early exceptions. Some results are inferred from later updates, running totals or management steps. The page also mentions a separate +91% running tally and an incomplete reconciliation. Neither the full exclusion ledger nor broker statements were supplied. Reentries can share a timestamp, as in rows 22 and 23. The ledger leaves long periods with no public calls, including June 2025 to August 2026.

## YouTube

[Video metadata](../data/youtube.csv) and [time-coded observations](../data/lessons.csv) come from vidIQ captions for six videos. Two also have vidIQ scene descriptions. The original caption and scene notes remain separate from the [47 actual frames](../data/observations.csv) examined in the selection review. The local viewer links each image directly to its YouTube second.

The public web player was unavailable in this environment. Using the included vidIQ media editor, I extracted ten bounded video excerpts, totaling 862 seconds across five videos, plus a direct frame at 16:41 of the trap lesson. I sampled the footage using contact sheets, inspected selected frames against the commentary and compared two dated episodes with the original record. This was a targeted review. No claim of viewing every minute is intended. The sixth video remains caption-only.

The [excerpt inventory](../data/excerpts.csv) records source ID, start inclusive, end exclusive, SHA-256 of each local excerpt and seconds sampled from the original video. The direct frame is separately labelled. The times are requested offsets, subject to encoding and frame rounding. The clips were used for inspection. They are excluded from the published repository and the study bundle. The JPEG hashes identify the reviewed files. A later re-encode or revised upload can differ.

To repeat this method where the feature is available, use the YouTube watch URL with vidIQ's trim_media operation at the listed boundaries, or extract_thumbnail at the single requested second. Check the credit quote first. Availability and quotas depend on the account. Local FFmpeg extraction from authorized files requires no vidIQ credits. No purchase was needed for these samples.

| Lesson | Most useful moments |
|---|---|
| [Smart money traps](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=250s) | 04:10 false reaction, 07:52 partials, 08:09 trend runner, 16:25 second sweep, 16:40 imbalance and protection |
| [Structure mistakes](https://www.youtube.com/watch?v=KFkkhR97paM&t=126s) | 02:06 complex pullback, 07:42 spring, 13:12 false breakdown |
| [Higher timeframes](https://www.youtube.com/watch?v=yQvXwQfYZho&t=609s) | 08:48 wait, 10:09 holding pair, 10:42 exception to structure break, 13:38 publication delay |
| [London setup](https://www.youtube.com/watch?v=vZ7gGHwBfB4&t=19s) | 00:19 two runs, internal M1 break and stop range |
| [Inducement of the day](https://www.youtube.com/watch?v=M0HNQdwZa9s&t=16s) | 00:16 Frankfurt timing, 00:31 subsequent London move |
| [Time game](https://www.youtube.com/watch?v=L63cdJiBRoI) | 00:00 describes a personal screenshot archive, with no verifiable data export |

[Glasp’s trap lesson summary](https://glasp.co/youtube/47r8zX2Tk2I) supplied an early cross-check. The later direct caption review takes precedence. December 2026 lessons fall after the tested period. They motivated exploratory rules only. No caption or outcome is an order instruction.

## X

The [public index](https://twstalker.com/WaqarAsim10) exposed five native media files from three December 22 posts. The [frame register](../data/frames.csv) lists the original status links, media URLs, file hashes, clip offsets and brief visual observations. Each post time is inferred from its numeric X identifier, using the high bits as milliseconds since X's epoch. This gives a publication clock, never a broker fill clock.

[First post](https://x.com/WaqarAsim10/status/2135377772658991285) · [Position update](https://x.com/WaqarAsim10/status/2135405976199344436) · [Follow-up](https://x.com/WaqarAsim10/status/2135408409113657451). The screens include perpetual contracts. The charts show positions already open or reviewed. Group all five clips as one episode outside the sample. They cannot independently verify the PDF.

A separate vidIQ X search covers recent English posts with high views and engagement. It has strong selection bias. [Three relevant posts](../data/posts.csv) are retained. The [September 24 result](https://x.com/WaqarAsim10/status/2103130186158141723) refers to Signal 90, a GBPUSD buy losing one point. PDF row 91 carries ledger ID 2026-SEP-090 and reports that loss. PDF row 90 is flat. The result text indexed at 14:31 UTC differs in time from the 14:28 update on p. 127. The association is plausible. It verifies neither the original call nor its timing.

## Rebuild media locally

The database and viewer work with missing media. Keep source files private. Install FFmpeg for video extraction. To rebuild the X frames from available authorized copies, name each local MP4 using the exact asset column including any suffix and run the following.

```bash
python frames.py /path/to/clips
make study PDF="/path/to/waqar asim proof.pdf"
```

For the exact excerpt files, place each as `private/screens/sourceN.mp4`, where N is the clip number. Run `python screens.py`. It checks the clip hashes before extracting frames. Alternatively place authorized full movies at `private/youtube/VIDEO_ID.mp4` and run `python screens.py --full`. The separately captured frame can be supplied as `private/screens/47r8zX2Tk2I_1001.jpg`. The full-file option also samples that time automatically when the JPEG is absent. Place optional covers in `private/covers/VIDEO_ID.jpg`.

Then run `make study` with the prepared chart windows and quote archive. Use the PDF option above to include all 315 document crops. The build can use the stills without the movies. It warns on any difference from the reviewed image hashes. Inspect any replacement visually. Local full movies also enable additional samples for the earlier caption notes. Source material stays outside Git.
