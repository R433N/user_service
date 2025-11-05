# import os, sys
# from PIL import Image
# from sqlalchemy import String, select, insert, delete, Column, UUID, Integer, update
# from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped


# class AvatarRespository:
#     def __init__(self, session: Session):
#         self.session = session

#     def roll(im: Image.Image, delta: int) -> Image.Image:
#         """Roll an image sideways."""
#         xsize, ysize = im.size

#         delta = delta % xsize
#         if delta == 0:
#             return im

#         part1 = im.crop((0, 0, delta, ysize))
#         part2 = im.crop((delta, 0, xsize, ysize))
#         im.paste(part1, (xsize - delta, 0, xsize, ysize))
#         im.paste(part2, (0, 0, xsize - delta, ysize))

#         return im

#     def merge(im1: Image.Image, im2: Image.Image) -> Image.Image:
#         w = im1.size[0] + im2.size[0]
#         h = max(im1.size[1], im2.size[1])
#         im = Image.new("RGBA", (w, h))

#         im.paste(im1)
#         im.paste(im2, (im1.size[0], 0))

#         return im

#     def rotate(im: Image.Image, degree) -> Image.Image:
#         out = im.rotate(degree)
#         return out
