function addBlogComment(blogId) {
    var comment = $('#reply-message').val();
    var parentId = $('#parent-id').val();
    $.get('/add_comment', {comment, blogId, parentId}).then(res => {
        $('#reply-message').val('');
        $('#parent-id').val('');
        $('#comments-area').html(res);
        document.getElementById('comments-area').scrollIntoView({behavior: 'smooth'});
    });
}

function replyComment(parentId) {
    $('#parent-id').val(parentId);
    document.getElementById('text-area').scrollIntoView({behavior: 'smooth'});
}


function addToOrder(productId) {
    var count = $('#qty').val();
    $.get('/add-to-order?product_id=' + productId + '&count=' + count).then(res => {
        if (res.status === 'success') {
            Swal.fire({
                position: "top-start",
                icon: "success",
                title: "محصول با موفقیت به سبد خرید اضافه شد",
                showConfirmButton: true,
                confirmButtonText: 'مشاهده سبد خرید',
                timer: 5000
            }).then((result) => {
                if (result.isConfirmed) {
                    window.location.href = '/user-cart/';
                } else {
                    location.reload();
                }
            })
        } else if (res.status === 'not-login') {
            Swal.fire({
                position: "center",
                icon: "warning",
                title: "برای خرید باید وارد سایت شوید",
                showConfirmButton: true,
                confirmButtonText: 'ورود به سایت',
                timer: 8000
            }).then((result) => {
                if (result.isConfirmed) {
                    window.location.href = '/login'
                }
            });
        }
    });
}


function removeProductFromOrder(productId){
    $.get('/remove-product?product_id='+productId).then(res=>{
        if (res.status === 'success'){
            $('#my_test').html(res.content);
        }
    })
}

function changeOrderItemCount(itemId,position){
    $.get('/change-item-count?item_id=' + itemId + '&position=' + position).then(res=>{
        if (res.status === 'success'){
            $('#my_test').html(res.content);
        }
    })
}