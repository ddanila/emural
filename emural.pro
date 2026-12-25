TEMPLATE = subdirs

SUBDIRS += \
    libural \
    ecvm \
    keydev
ecvm.depends = libural
keydev.depends = libural
