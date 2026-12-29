# VSL v4 build (Clauser's, 34 to 100)
Raw take: WIN_20261229_10_44_10_Pro.mp4 (copy as raw.mp4 in /home/claude).
1. python3 scenes.py        -> renders every scene state to png/ (edit scene text/timings in scenes.py)
2. python3 compose.py render 0 206.4 vid_tmp.mp4
3. ffmpeg -i vid_tmp.mp4 -i raw.mp4 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -t 206.4 "VSL v4 - animated.mp4"
To change one scene: edit it in scenes.py, run `python3 scenes.py <index>`, re-render.
words.json = word timings from the recording (captions come from this).
