# VSL v4 build (Clauser's, 34 to 100), v3b style
Raw take: WIN_20261229_10_44_10_Pro.mp4 (copy to /home/claude/raw.mp4).
1. python3 scenes2.py            -> renders every layer to png2/ (edit scene text/timings in scenes2.py; each element = one layer with its own entrance time)
   python3 scenes2.py 7          -> re-render just scene index 7
2. python3 compose2.py still 33.5 66   -> preview frames to /tmp/still_<t>.jpg
3. python3 compose2.py render 0 206.4 vid_tmp2.mp4
4. python3 sfx.py   (whoosh/chime/click track + voice to -14 LUFS -> /tmp/mix.wav)
5. ffmpeg -i vid_tmp2.mp4 -i /tmp/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k "VSL v4 - animated.mp4"
usmap.json comes from make.mjs (npm i us-atlas d3-geo topojson-client).
