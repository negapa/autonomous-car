import cv2
from sign import Merge
from picamera2 import Picamera2


def main():
    # Create an instance of the Merge class
    sign = Merge()

    """
    Opens a video capture from camera index 1 and passes frames to process_frame
    """
    # Initialize video capture from camera index 1

    # picamsign = Picamera2()
    # camera_config = picamsign.create_preview_configuration(main={"size": (640, 480)}, controls={"FrameRate": 90})
    # picamsign.configure(camera_config)

    # picamsign.start()
    cap = cv2.VideoCapture(1)

    

    print("Video capture started. Press ESC to exit.")
    
    while True:
        
        
        
        _ ,sframe = cap.read()
        # sframe = cv2.cvtColor(sframe, cv2.COLOR_BGR2RGB)
        # Capture frame-by-frame
        
        # Process the captured frame
        sign.process_frame(sframe)
        
        # Display the resulting frame
        # cv2.imshow('Camera Feed', frame)
        
        # Break the loop when ESC is pressed
        if cv2.waitKey(1) & 0xFF == 27:
            break
    
    # Release the capture and close windows
    picamsign.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()