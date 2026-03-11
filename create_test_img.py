from PIL import Image, ImageDraw

def create_test_image(path):
    img = Image.new('RGB', (150, 150), color = (73, 109, 137))
    d = ImageDraw.Draw(img)
    d.text((10,10), "Test Avatar", fill=(255,255,0))
    img.save(path)

create_test_image('test_avatar.png')
print("Test image created: test_avatar.png")
