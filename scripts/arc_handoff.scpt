on run argv
    if (count of argv) is less than 1 then error "video path is required"
    tell application "Arc"
        activate
        open location "https://studio.youtube.com/channel/UCunodltJ_vMUwXCdyL1YEJg/videos/upload"
        open location "https://www.facebook.com/pages/?category=your_pages"
        open location "https://www.instagram.com/"
        open location "https://www.tiktok.com/tiktokstudio/upload"
    end tell
    return "Arc upload pages opened for " & (item 1 of argv)
end run
